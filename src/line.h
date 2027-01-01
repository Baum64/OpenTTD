/*
 * This file is part of OpenTTD.
 * OpenTTD is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 2.
 * OpenTTD is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
 * See the GNU General Public License for more details. You should have received a copy of the GNU General Public License along with OpenTTD. If not, see <https://www.gnu.org/licenses/old-licenses/gpl-2.0>.
 */

/** @file line.h Lines: vehicles which carry the same cargo between the same stations, and the distance between them. */

#ifndef LINE_H
#define LINE_H

#include "cargo_type.h"
#include "station_type.h"
#include "timer/timer_game_tick.h"
#include "vehicle_type.h"

struct Vehicle;

/** What vehicles need to have in common to belong to the same line. */
struct LineKey {
	VehicleType type; ///< Type of the vehicle.
	CargoType cargo; ///< Cargo with the largest capacity.
	std::vector<StationID> stations; ///< Stations in the order they are visited, starting with the lowest number.
	VehicleID single; ///< The first vehicle of the shared orders when there are no stations to compare, otherwise invalid.

	auto operator<=>(const LineKey &) const = default;

	LineKey(const Vehicle *v);
};

/** Measured values of a line which keeps its distance. */
struct LineSpacing {
	StationID station = StationID::Invalid(); ///< The station where vehicles wait, the same one for all of the line.
	TimerGameTick::Ticks interval = 0; ///< Ticks between two departures, 0 as long as no round trip was measured.
	TimerGameTick::TickCounter last_departure = 0; ///< When a vehicle last left the station, 0 if unknown.
};

CargoType GetMainCargo(const Vehicle *v);

bool CanKeepDistance(const Vehicle *v);
LineSpacing GetLineSpacing(const Vehicle *v);
bool MustKeepDistance(Vehicle *v);
void NoteLineDeparture(Vehicle *v);

#endif /* LINE_H */
