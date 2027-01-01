/*
 * This file is part of OpenTTD.
 * OpenTTD is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 2.
 * OpenTTD is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
 * See the GNU General Public License for more details. You should have received a copy of the GNU General Public License along with OpenTTD. If not, see <https://www.gnu.org/licenses/old-licenses/gpl-2.0>.
 */

/** @file line.cpp Implementation of lines, and of the distance between their vehicles. */

#include "stdafx.h"
#include "line.h"
#include "aircraft.h"
#include "cargotype.h"
#include "command_func.h"
#include "company_func.h"
#include "map_func.h"
#include "order_base.h"
#include "station_base.h"
#include "timer/timer_game_economy.h"
#include "vehicle_base.h"
#include "vehicle_cmd.h"
#include "window_func.h"

#include "table/strings.h"

#include "safeguards.h"

static constexpr uint SPACING_CHECK_TICKS = 16; ///< A waiting vehicle only looks for the others every so many ticks.
static constexpr uint SPACING_MAX_WAIT = 60 * Ticks::DAY_TICKS; ///< Longest time a vehicle waits at once. Large gaps need several round trips.
static constexpr uint SPACING_QUEUE_RAIL = 20; ///< Trains standing within this distance may be held up by a waiting one.
static constexpr uint SPACING_QUEUE_OTHER = 4; ///< The same for road vehicles and ships.
static constexpr uint SPACING_QUEUE_AIR = 25; ///< Aircraft flying within this distance may be looking for a place to land.

/**
 * Get the cargo a vehicle has the largest capacity for.
 * @param v The vehicle.
 * @return The cargo, or #INVALID_CARGO if it cannot carry anything.
 */
CargoType GetMainCargo(const Vehicle *v)
{
	CargoArray capacity{};
	for (const Vehicle *u = v; u != nullptr; u = u->Next()) {
		if (IsValidCargoType(u->cargo_type)) capacity[u->cargo_type] += u->cargo_cap;
	}
	auto most = std::ranges::max_element(capacity);
	return *most > 0 ? static_cast<CargoType>(std::distance(std::begin(capacity), most)) : INVALID_CARGO;
}

/**
 * Create the key of a vehicle.
 * @param v The vehicle.
 */
LineKey::LineKey(const Vehicle *v) : type(v->type), cargo(GetMainCargo(v)), single(VehicleID::Invalid())
{
	for (const Order &order : v->Orders()) {
		if (order.IsType(OT_GOTO_STATION)) this->stations.push_back(order.GetDestination().ToStationID());
	}
	if (this->stations.size() < 2) {
		this->single = v->FirstShared()->index;
	} else {
		/* It does not matter where the orders start. */
		std::ranges::rotate(this->stations, std::ranges::min_element(this->stations));
	}
}

/**
 * Check whether a vehicle has orders which allow to keep the distance to the others.
 * @param v The vehicle.
 * @return Whether it goes to several stations and never waits for a full load, as that decides about the departure already.
 */
bool CanKeepDistance(const Vehicle *v)
{
	if (v->HasFullLoadOrder() || v->HasUnbunchingOrder()) return false;
	const LineKey key(v);
	return key.stations.size() >= 2 && std::ranges::any_of(key.stations, [&key](StationID st) { return st != key.stations.front(); });
}

/**
 * Get the station where the vehicles of a line wait for the right distance.
 * @param v Any vehicle of the line.
 * @return The station with the lowest number, which is the same one for all vehicles, wherever their orders start.
 */
static StationID GetSpacingStation(const Vehicle *v)
{
	StationID station = StationID::Invalid();
	for (const Order &order : v->Orders()) {
		if (order.IsType(OT_GOTO_STATION)) station = std::min(station, order.GetDestination().ToStationID());
	}
	return station;
}

/**
 * Calculate the distance for the line of a vehicle.
 * @param v Any vehicle of the line.
 * @return The values. The interval is a full round trip divided by the number of vehicles.
 */
LineSpacing GetLineSpacing(const Vehicle *v)
{
	const LineKey key(v);
	LineSpacing spacing{.station = GetSpacingStation(v)};
	uint count = 0;
	std::vector<TimerGameTick::Ticks> round_trips;
	for (const Vehicle *u : Vehicle::Iterate()) {
		if (u->type != v->type || u->owner != v->owner || !u->vehicle_flags.Test(VehicleFlag::KeepDistance) || !u->IsPrimaryVehicle()) continue;
		if (u->vehstatus.Any({VehState::Stopped, VehState::Crashed}) || LineKey(u) != key) continue;
		count++;
		if (u->line_round_trip > 0) round_trips.push_back(u->line_round_trip);
		spacing.last_departure = std::max(spacing.last_departure, u->line_departure);
	}
	if (count < 2 || round_trips.empty()) return spacing;

	/* A single vehicle that broke down or was stopped for long does not change the median. */
	auto middle = round_trips.begin() + (round_trips.size() - 1) / 2;
	std::ranges::nth_element(round_trips, middle);
	spacing.interval = *middle / static_cast<TimerGameTick::Ticks>(count);
	return spacing;
}

/**
 * Check whether other vehicles probably cannot go on because of a waiting one.
 * @param v The waiting vehicle.
 * @return Whether there are any.
 */
static bool IsHoldingUpOthers(const Vehicle *v)
{
	const LineKey key(v);
	const uint distance = v->type == VehicleType::Train ? SPACING_QUEUE_RAIL : v->type == VehicleType::Aircraft ? SPACING_QUEUE_AIR : SPACING_QUEUE_OTHER;
	for (const Vehicle *u : Vehicle::Iterate()) {
		if (u == v || u->type != v->type || !u->IsPrimaryVehicle() || u->vehstatus.Any({VehState::Stopped, VehState::Crashed})) continue;
		if (DistanceManhattan(u->tile, v->tile) > distance) continue;

		if (v->type == VehicleType::Aircraft) {
			const Aircraft *a = Aircraft::From(u);
			if (a->state == FLYING && a->targetairport == v->last_station_visited) return true;
			continue;
		}
		if (u->cur_speed > 0 || u->breakdown_ctr == 1 || u->current_order.IsType(OT_LOADING)) continue;
		/* On roads and water the next one of the line would only have to wait as well. On rails it may block a junction. */
		if (v->type != VehicleType::Train && u->owner == v->owner && LineKey(u) == key) continue;
		return true;
	}
	return false;
}

/**
 * Check whether a vehicle that finished loading has to wait, because it is too close to the one ahead.
 * @param v The vehicle.
 * @return Whether it stays at the station.
 */
bool MustKeepDistance(Vehicle *v)
{
	if (!v->vehicle_flags.Test(VehicleFlag::KeepDistance)) return false;
	if (v->line_ready != 0 && (TimerGameTick::counter + v->index.base()) % SPACING_CHECK_TICKS != 0) return true;
	if (v->last_station_visited != GetSpacingStation(v) || !CanKeepDistance(v)) return false;

	if (v->line_ready == 0) {
		/* Without the time spent waiting, otherwise the intervals would grow with each round trip. */
		v->line_ready = TimerGameTick::counter;
		if (v->line_departure != 0) v->line_round_trip = ClampTo<TimerGameTick::Ticks>(v->line_ready - v->line_departure);
	}

	if (TimerGameTick::counter >= v->line_ready + SPACING_MAX_WAIT) return false;
	const LineSpacing spacing = GetLineSpacing(v);
	if (spacing.interval == 0 || TimerGameTick::counter >= spacing.last_departure + spacing.interval) return false;
	return !IsHoldingUpOthers(v);
}

/**
 * Remember when a vehicle left the station where its line keeps the distance.
 * @param v The vehicle, which is about to leave #Vehicle::last_station_visited.
 */
void NoteLineDeparture(Vehicle *v)
{
	if (!v->vehicle_flags.Test(VehicleFlag::KeepDistance)) return;
	v->line_ready = 0;
	if (v->last_station_visited == GetSpacingStation(v)) v->line_departure = TimerGameTick::counter;
}

/**
 * Switch on or off that all vehicles of a line keep their distance.
 * @param flags The flags of the command.
 * @param veh_id Any vehicle of the line.
 * @param keep_distance Whether to keep the distance.
 * @return The cost of this operation or an error.
 */
CommandCost CmdSetLineSpacing(DoCommandFlags flags, VehicleID veh_id, bool keep_distance)
{
	const Vehicle *v = Vehicle::GetIfValid(veh_id);
	if (v == nullptr || !v->IsPrimaryVehicle()) return CMD_ERROR;

	CommandCost ret = CheckOwnership(v->owner);
	if (ret.Failed()) return ret;
	if (keep_distance && !CanKeepDistance(v)) return CommandCost(STR_ERROR_LINE_CAN_T_KEEP_DISTANCE);

	if (flags.Test(DoCommandFlag::Execute)) {
		const LineKey key(v);
		for (Vehicle *u : Vehicle::Iterate()) {
			if (u->type != v->type || u->owner != v->owner || !u->IsPrimaryVehicle() || LineKey(u) != key) continue;
			if (u->vehicle_flags.Test(VehicleFlag::KeepDistance) == keep_distance) continue;
			u->vehicle_flags.Set(VehicleFlag::KeepDistance, keep_distance);
			u->line_departure = 0;
			u->line_ready = 0;
			u->line_round_trip = 0;
		}
		InvalidateWindowData(WindowClass::LineOverview, 0);
	}
	return CommandCost();
}
