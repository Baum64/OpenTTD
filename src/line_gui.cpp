/*
 * This file is part of OpenTTD.
 * OpenTTD is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 2.
 * OpenTTD is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
 * See the GNU General Public License for more details. You should have received a copy of the GNU General Public License along with OpenTTD. If not, see <https://www.gnu.org/licenses/old-licenses/gpl-2.0>.
 */

/** @file line_gui.cpp The GUI for the overview of all lines of a company, and what is wrong with them. */

#include "stdafx.h"
#include "line_gui.h"
#include "cargotype.h"
#include "command_func.h"
#include "company_base.h"
#include "company_func.h"
#include "gfx_func.h"
#include "gui.h"
#include "industry.h"
#include "line.h"
#include "order_base.h"
#include "palette_func.h"
#include "station_base.h"
#include "station_func.h"
#include "string_func.h"
#include "strings_func.h"
#include "textbuf_gui.h"
#include "timer/timer.h"
#include "timer/timer_game_economy.h"
#include "timer/timer_window.h"
#include "vehicle_base.h"
#include "vehicle_cmd.h"
#include "vehicle_func.h"
#include "vehicle_gui.h"
#include "vehiclelist.h"
#include "viewport_func.h"
#include "warehouse_gui.h"
#include "window_func.h"
#include "window_gui.h"

#include "widgets/line_widget.h"

#include "table/strings.h"

#include "safeguards.h"

/** What is wrong with a line, the most important first. */
enum class LineHintType : uint8_t {
	NoOrders, ///< There are less than two stations to go to.
	Lost, ///< Vehicles do not find their way.
	Stopped, ///< Vehicles are stopped, in a depot or elsewhere.
	Loss, ///< The line lost money last year.
	IndustryFull, ///< The stockpile at the destination is full, so only a part gets paid.
	StorageFull, ///< The station with the waiting cargo cannot take more.
	Queue, ///< Most of the vehicles wait for cargo.
	IndustryWeak, ///< The industry at the destination is about to shrink.
	Bunched, ///< The vehicles drive close together instead of keeping their distance.
	PoorRating, ///< The station only gets a small part of the cargo.
	Old, ///< Vehicles reached their maximum age.
};

/** One thing that is wrong with a line. */
struct LineHint {
	LineHintType type; ///< What is wrong.
	TileIndex tile; ///< Where to look.
	uint amount = 0; ///< Number of vehicles, amount of cargo or percentage, depending on the type.
	StationID station = StationID::Invalid(); ///< The station this is about, if any.
	IndustryID industry = IndustryID::Invalid(); ///< The industry this is about, if any.
};

/** Vehicles which carry the same cargo between the same stations. */
struct Line {
	std::vector<VehicleID> vehicles{}; ///< The vehicles.
	bool shared = true; ///< Whether all of them share their orders.
	bool keep_distance = false; ///< Whether they keep their distance.
	VehicleType type = VehicleType::Invalid; ///< Type of the vehicles.
	CargoType cargo = INVALID_CARGO; ///< Cargo with the largest capacity.
	StationID from = StationID::Invalid(); ///< First station.
	StationID to = StationID::Invalid(); ///< Station farthest away from the first one.
	uint stations = 0; ///< Number of different stations.
	std::string name{}; ///< Cargo and stations.
	Money profit_this_year = 0; ///< Profit of all vehicles in this year.
	Money profit_last_year = 0; ///< Profit of all vehicles in the last year.
	std::optional<uint> load{}; ///< Average load factor in percent, if it is known.
	std::optional<uint> waiting{}; ///< Cargo waiting at the fullest station to load at, if there is one.
	std::vector<LineHint> hints{}; ///< What is wrong, the most important first.
};

static constexpr uint LINE_STORAGE_FULL_PERCENT = 90; ///< From this share of its capacity on a station counts as full.
static constexpr uint LINE_POOR_RATING_PERCENT = 40; ///< Ratings below this get a hint.
static constexpr uint LINE_QUEUE_VEHICLES = 3; ///< Minimum number of waiting vehicles for a hint.
static constexpr uint LINE_LOAD_DAYS = 180; ///< Number of days over which the load factor is averaged.
static constexpr uint LINE_BUNCHED_PERCENT = 60; ///< From this standard deviation of the time between two arrivals, in percent of the average, vehicles count as bunched.
static constexpr uint LINE_BUNCHED_ARRIVALS = 12; ///< Number of arrivals to watch before there is a hint.
static constexpr uint LINE_ARRIVALS = 24; ///< Number of arrivals over which the time between them is averaged.

/** Average load factor of a vehicle. */
struct VehicleLoad {
	float load = 0; ///< Average share of the capacity which was used, from 0 to 1.
	uint days = 0; ///< Number of days that were counted, up to #LINE_LOAD_DAYS.
	TimerGameEconomy::Date age{}; ///< Age of the vehicle when it was last checked, to notice when the number is used for another vehicle.
};

/**
 * Load factor of the vehicles of the local company.
 * This is only collected for showing it: it is neither saved nor the same for all players.
 */
static std::map<VehicleID, VehicleLoad> _vehicle_loads;

/** How regularly the vehicles of a line arrive at its first station. */
struct LineArrivals {
	std::map<VehicleID, StationID> last_visited{}; ///< The station each vehicle visited last.
	TimerGameEconomy::Date last{}; ///< Date of the last arrival.
	uint count = 0; ///< Number of arrivals that were counted.
	float days = 0; ///< Average number of days between two arrivals.
	float square = 0; ///< Average square of that number.
};

/** Arrivals of the lines of the local company, only collected for showing a hint like #_vehicle_loads. */
static std::map<LineKey, LineArrivals> _line_arrivals;

/** Look for vehicles which arrived since yesterday. */
static void CollectLineArrivals()
{
	std::map<LineKey, std::vector<const Vehicle *>> lines;
	for (const Vehicle *v : Vehicle::Iterate()) {
		if (v->owner == _local_company && v->IsPrimaryVehicle()) lines[LineKey(v)].push_back(v);
	}
	std::erase_if(_line_arrivals, [&lines](const auto &entry) { return !lines.contains(entry.first); });

	for (const auto &[key, vehicles] : lines) {
		if (vehicles.size() < 2 || key.stations.size() < 2) continue;
		LineArrivals &arrivals = _line_arrivals[key];
		std::map<VehicleID, StationID> visited;
		for (const Vehicle *v : vehicles) {
			visited[v->index] = v->last_station_visited;
			auto it = arrivals.last_visited.find(v->index);
			if (it == arrivals.last_visited.end() || it->second == v->last_station_visited || v->last_station_visited != key.stations.front()) continue;

			if (arrivals.last != TimerGameEconomy::Date{}) {
				const float days = static_cast<float>((TimerGameEconomy::date - arrivals.last).base());
				arrivals.count++;
				const uint weight = std::min(arrivals.count, LINE_ARRIVALS);
				arrivals.days += (days - arrivals.days) / weight;
				arrivals.square += (days * days - arrivals.square) / weight;
			}
			arrivals.last = TimerGameEconomy::date;
		}
		arrivals.last_visited = std::move(visited);
	}
}

/**
 * Check whether the vehicles of a line arrive in bunches.
 * @param v Any vehicle of the line.
 * @return Whether the time between two arrivals varies a lot.
 */
static bool IsLineBunched(const Vehicle *v)
{
	auto it = _line_arrivals.find(LineKey(v));
	if (it == _line_arrivals.end() || it->second.count < LINE_BUNCHED_ARRIVALS) return false;
	const LineArrivals &arrivals = it->second;
	const float limit = arrivals.days * LINE_BUNCHED_PERCENT / 100;
	return arrivals.square - arrivals.days * arrivals.days >= limit * limit;
}

/** Collect the load factor of all vehicles which are on their way, and the arrivals of all lines. */
static const IntervalTimer<TimerGameEconomy> _vehicle_load_daily({TimerGameEconomy::Trigger::Day, TimerGameEconomy::Priority::None}, [](auto)
{
	static TimerGameEconomy::Date last_date{};
	static CompanyID last_company = CompanyID::Invalid();

	/* Another game or company: the numbers belong to other vehicles now. */
	if (TimerGameEconomy::date != last_date + 1 || _local_company != last_company) {
		_vehicle_loads.clear();
		_line_arrivals.clear();
	}
	last_date = TimerGameEconomy::date;
	last_company = _local_company;
	if (!Company::IsValidID(_local_company)) return;

	std::erase_if(_vehicle_loads, [](const auto &entry) {
		const Vehicle *v = Vehicle::GetIfValid(entry.first);
		return v == nullptr || !v->IsPrimaryVehicle() || v->owner != _local_company || v->economy_age < entry.second.age;
	});

	CollectLineArrivals();

	for (const Vehicle *v : Vehicle::Iterate()) {
		if (v->owner != _local_company || !v->IsPrimaryVehicle()) continue;
		if (v->vehstatus.Any({VehState::Stopped, VehState::Crashed}) || v->current_order.IsType(OT_LOADING) || v->IsInDepot()) continue;

		uint capacity = 0, stored = 0;
		for (const Vehicle *u = v; u != nullptr; u = u->Next()) {
			capacity += u->cargo_cap;
			stored += u->cargo.StoredCount();
		}
		if (capacity == 0) continue;

		VehicleLoad &entry = _vehicle_loads[v->index];
		entry.days = std::min(entry.days + 1, LINE_LOAD_DAYS);
		entry.load += (std::min(1.0f, static_cast<float>(stored) / capacity) - entry.load) / entry.days;
		entry.age = v->economy_age;
	}
});

/**
 * Find the industry a station delivers a cargo to, if its stockpile matters.
 * @param st The station.
 * @param cargo The cargo.
 * @return The industry, or \c nullptr if at least one destination takes everything.
 */
static const Industry *GetLimitedDestination(const Station *st, CargoType cargo)
{
	const Industry *result = nullptr;
	for (const auto &entry : st->industries_near) {
		const Industry *ind = entry.industry;
		if (!ind->IsCargoAccepted(cargo)) continue;
		if (!ind->HasLimitedThroughput()) return nullptr;
		if (result == nullptr) result = ind;
	}
	return result;
}

/**
 * Check the stations of a line.
 * @param line The line.
 * @param front Any vehicle of the line.
 */
static void CheckLineStations(Line &line, const Vehicle *front)
{
	std::set<StationID> checked;
	for (const Order &order : front->Orders()) {
		if (!order.IsType(OT_GOTO_STATION) || !IsValidCargoType(line.cargo)) continue;
		const Station *st = Station::GetIfValid(order.GetDestination().ToStationID());
		if (st == nullptr || !checked.insert(st->index).second) continue;

		const GoodsEntry &ge = st->goods[line.cargo];
		const TownAcceptanceEffect effect = CargoSpec::Get(line.cargo)->town_acceptance_effect;
		const bool both_ways = effect == TownAcceptanceEffect::Passengers || effect == TownAcceptanceEffect::Mail;
		const bool accepted = ge.status.Test(GoodsEntry::State::Acceptance);

		if (order.GetLoadType() != OrderLoadType::NoLoad && ge.HasRating() && (both_ways || !accepted)) {
			const uint waiting = ge.TotalCount();
			line.waiting = std::max(line.waiting.value_or(0), waiting);

			if (waiting * 100 >= GetStationStorage(st).GetCapacity(CargoSpec::Get(line.cargo)) * LINE_STORAGE_FULL_PERCENT) {
				line.hints.emplace_back(LineHintType::StorageFull, st->xy, waiting, st->index);
			} else {
				uint queue = 0;
				for (VehicleID id : line.vehicles) {
					const Vehicle *v = Vehicle::Get(id);
					if (v->current_order.IsType(OT_LOADING) && v->current_order.IsFullLoadOrder() && v->last_station_visited == st->index) queue++;
				}
				if (queue >= LINE_QUEUE_VEHICLES && queue * 2 >= line.vehicles.size()) line.hints.emplace_back(LineHintType::Queue, st->xy, queue, st->index);
			}

			const uint rating = ToPercent8(ge.rating);
			if (rating < LINE_POOR_RATING_PERCENT) line.hints.emplace_back(LineHintType::PoorRating, st->xy, rating, st->index);
		}

		if (accepted && order.GetUnloadType() != OrderUnloadType::NoUnload && order.GetUnloadType() != OrderUnloadType::Transfer) {
			const Industry *ind = GetLimitedDestination(st, line.cargo);
			if (ind == nullptr) continue;
			if (ind->GetCargoAccepted(line.cargo)->waiting >= ind->GetStockpileCapacity()) {
				line.hints.emplace_back(LineHintType::IndustryFull, ind->location.GetCentreTile(), 0, st->index, ind->index);
			} else if (ind->IsThroughputWeak()) {
				line.hints.emplace_back(LineHintType::IndustryWeak, ind->location.GetCentreTile(), 0, st->index, ind->index);
			}
		}
	}
}

/**
 * Check the vehicles of a line.
 * @param line The line.
 */
static void CheckLineVehicles(Line &line)
{
	LineHint lost{LineHintType::Lost, INVALID_TILE}, stopped{LineHintType::Stopped, INVALID_TILE}, old{LineHintType::Old, INVALID_TILE};
	auto count = [](LineHint &hint, const Vehicle *v) {
		if (hint.amount++ == 0) hint.tile = v->tile;
	};

	const TimerGameEconomy::Date last_year_start = TimerGameEconomy::ConvertYMDToDate(TimerGameEconomy::year - 1, 0, 1);
	Money profit = 0;
	for (VehicleID id : line.vehicles) {
		const Vehicle *v = Vehicle::Get(id);
		if (v->vehstatus.Test(VehState::Stopped)) {
			count(stopped, v);
		} else if (v->vehicle_flags.Test(VehicleFlag::PathfinderLost)) {
			count(lost, v);
		}
		/* Vehicles which get replaced automatically do not need any attention. */
		if (v->age >= v->max_age && !Company::Get(v->owner)->settings.engine_renew) count(old, v);
		/* The first year contains the time until the first delivery, so it does not count. */
		if (TimerGameEconomy::date - v->economy_age.base() < last_year_start) profit += v->GetDisplayProfitLastYear();
	}

	for (const LineHint &hint : {lost, stopped, old}) {
		if (hint.amount > 0) line.hints.push_back(hint);
	}
	const Vehicle *front = Vehicle::Get(line.vehicles.front());
	if (!line.keep_distance && line.vehicles.size() >= 2 && CanKeepDistance(front) && IsLineBunched(front)) {
		line.hints.emplace_back(LineHintType::Bunched, front->tile);
	}
	if (profit < 0) line.hints.emplace_back(LineHintType::Loss, Vehicle::Get(line.vehicles.front())->tile);
}

/**
 * Collect everything about a line.
 * @param vehicles The vehicles of the line, there must be at least one.
 * @return The line.
 */
static Line BuildLine(const std::vector<const Vehicle *> &vehicles)
{
	const Vehicle *front = vehicles.front();

	Line line;
	line.type = front->type;
	line.cargo = GetMainCargo(front);

	float load = 0;
	uint load_vehicles = 0;
	for (const Vehicle *v : vehicles) {
		line.vehicles.push_back(v->index);
		line.shared &= v->FirstShared() == front->FirstShared();
		line.keep_distance |= v->vehicle_flags.Test(VehicleFlag::KeepDistance);
		line.profit_this_year += v->GetDisplayProfitThisYear();
		line.profit_last_year += v->GetDisplayProfitLastYear();
		if (auto it = _vehicle_loads.find(v->index); it != _vehicle_loads.end()) {
			load += it->second.load;
			load_vehicles++;
		}
	}
	if (load_vehicles > 0) line.load = static_cast<uint>(load * 100 / load_vehicles + 0.5f);

	std::set<StationID> stations;
	const Station *from = nullptr;
	const Station *to = nullptr;
	for (const Order &order : front->Orders()) {
		if (!order.IsType(OT_GOTO_STATION)) continue;
		const Station *st = Station::GetIfValid(order.GetDestination().ToStationID());
		if (st == nullptr || !stations.insert(st->index).second) continue;
		if (from == nullptr) {
			from = st;
		} else if (to == nullptr || DistanceManhattan(from->xy, st->xy) > DistanceManhattan(from->xy, to->xy)) {
			to = st;
		}
	}
	line.stations = static_cast<uint>(stations.size());
	if (from != nullptr) line.from = from->index;
	if (to != nullptr) line.to = to->index;

	if (to == nullptr) {
		line.name = GetString(STR_LINES_NAME_NO_ORDERS, front->index);
		line.hints.emplace_back(LineHintType::NoOrders, front->tile);
	} else {
		StringID cargo = IsValidCargoType(line.cargo) ? CargoSpec::Get(line.cargo)->name : STR_LINES_NO_CARGO;
		line.name = line.stations > 2 ? GetString(STR_LINES_NAME_VIA, cargo, line.from, line.to, line.stations - 2) : GetString(STR_LINES_NAME, cargo, line.from, line.to);
		CheckLineStations(line, front);
	}
	CheckLineVehicles(line);
	std::ranges::stable_sort(line.hints, {}, &LineHint::type);
	return line;
}

/**
 * Get a few words about what is wrong.
 * @param hint The hint.
 * @return The text.
 */
static std::string GetHintText(const LineHint &hint)
{
	switch (hint.type) {
		case LineHintType::NoOrders: return GetString(STR_LINES_HINT_NO_ORDERS);
		case LineHintType::Lost: return GetString(STR_LINES_HINT_LOST, hint.amount);
		case LineHintType::Stopped: return GetString(STR_LINES_HINT_STOPPED, hint.amount);
		case LineHintType::Loss: return GetString(STR_LINES_HINT_LOSS);
		case LineHintType::IndustryFull: return GetString(STR_LINES_HINT_INDUSTRY_FULL);
		case LineHintType::StorageFull: return GetString(STR_LINES_HINT_STORAGE_FULL);
		case LineHintType::Queue: return GetString(STR_LINES_HINT_QUEUE, hint.amount);
		case LineHintType::IndustryWeak: return GetString(STR_LINES_HINT_INDUSTRY_WEAK);
		case LineHintType::Bunched: return GetString(STR_LINES_HINT_BUNCHED);
		case LineHintType::PoorRating: return GetString(STR_LINES_HINT_POOR_RATING, hint.amount);
		case LineHintType::Old: return GetString(STR_LINES_HINT_OLD, hint.amount);
		default: NOT_REACHED();
	}
}

/**
 * Get a sentence about what is wrong and what to do about it.
 * @param line The line.
 * @param hint The hint of the line.
 * @return The text.
 */
static std::string GetHintDetails(const Line &line, const LineHint &hint)
{
	switch (hint.type) {
		case LineHintType::NoOrders: return GetString(STR_LINES_DETAILS_NO_ORDERS);
		case LineHintType::Lost: return GetString(STR_LINES_DETAILS_LOST, hint.amount);
		case LineHintType::Stopped: return GetString(STR_LINES_DETAILS_STOPPED, hint.amount);
		case LineHintType::Loss: return GetString(STR_LINES_DETAILS_LOSS);
		case LineHintType::IndustryFull: return GetString(STR_LINES_DETAILS_INDUSTRY_FULL, hint.industry);
		case LineHintType::StorageFull: {
			const bool warehouse = IsDurableCargo(CargoSpec::Get(line.cargo)) && HasWarehouses();
			return GetString(warehouse ? STR_LINES_DETAILS_STORAGE_FULL_WAREHOUSE : STR_LINES_DETAILS_STORAGE_FULL, hint.station, line.cargo, hint.amount);
		}
		case LineHintType::Queue: return GetString(STR_LINES_DETAILS_QUEUE, hint.amount, hint.station);
		case LineHintType::IndustryWeak: return GetString(STR_LINES_DETAILS_INDUSTRY_WEAK, hint.industry);
		case LineHintType::Bunched: return GetString(STR_LINES_DETAILS_BUNCHED);
		case LineHintType::PoorRating: return GetString(STR_LINES_DETAILS_POOR_RATING, hint.station, hint.amount);
		case LineHintType::Old: return GetString(STR_LINES_DETAILS_OLD, hint.amount);
		default: NOT_REACHED();
	}
}

/**
 * Is this a problem that stops or costs something, and not just a chance to improve?
 * @param hint The hint.
 * @return \c true iff it is urgent.
 */
static bool IsUrgent(const LineHint &hint)
{
	return hint.type <= LineHintType::IndustryFull;
}

/** Window with one row for each line of the local company. */
struct LineOverviewWindow : Window {
	static constexpr uint INFO_LINES = 8; ///< Number of text lines to reserve for the details.

	/** Widgets with the title of a column, from left to right. */
	static constexpr WidgetID COLUMNS[] = {WID_LO_SORT_NAME, WID_LO_SORT_VEHICLES, WID_LO_SORT_PROFIT, WID_LO_SORT_LOAD, WID_LO_SORT_WAITING, WID_LO_SORT_HINT};

	static inline bool problems_only = false; ///< Whether to only show lines with a hint.
	static inline WidgetID sort_column = WID_LO_SORT_HINT; ///< The column to sort by.
	static inline bool sort_descending = false; ///< Whether the order is reversed.

	std::vector<Line> lines{}; ///< The lines to show.
	uint total = 0; ///< Number of all lines.
	uint total_hints = 0; ///< Number of lines with a hint.
	std::vector<VehicleID> selected{}; ///< Vehicles of the selected line, as any of them may get sold.
	uint next_hint = 0; ///< Hint to move the main view to with the next click.
	Scrollbar *vscroll = nullptr; ///< Scrollbar of the list.

	LineOverviewWindow(WindowDesc &desc, WindowNumber window_number) : Window(desc)
	{
		this->CreateNestedTree();
		this->vscroll = this->GetScrollbar(WID_LO_SCROLLBAR);
		this->FinishInitNested(window_number);
		this->BuildLines();
	}

	/**
	 * Get the line that is selected.
	 * @return The line, or \c nullptr if there is none.
	 */
	const Line *GetSelectedLine() const
	{
		for (VehicleID id : this->selected) {
			auto it = std::ranges::find_if(this->lines, [id](const Line &line) { return std::ranges::find(line.vehicles, id) != line.vehicles.end(); });
			if (it != this->lines.end()) return &*it;
		}
		return nullptr;
	}

	/**
	 * Compare two lines by the column to sort by.
	 * @param a The first line.
	 * @param b The second line.
	 * @return \c true iff the first line comes before the second one.
	 */
	static bool CompareLines(const Line &a, const Line &b)
	{
		auto by_name = [&]() { return StrNaturalCompare(a.name, b.name) < 0; };
		auto compare = [&](const auto &key_a, const auto &key_b) { return key_a != key_b ? key_a < key_b : by_name(); };
		switch (sort_column) {
			case WID_LO_SORT_VEHICLES: return compare(a.vehicles.size(), b.vehicles.size());
			case WID_LO_SORT_PROFIT: return compare(a.profit_last_year, b.profit_last_year);
			case WID_LO_SORT_LOAD: return compare(a.load, b.load);
			case WID_LO_SORT_WAITING: return compare(a.waiting, b.waiting);
			case WID_LO_SORT_HINT: {
				auto importance = [](const Line &line) { return line.hints.empty() ? UINT_MAX : to_underlying(line.hints.front().type); };
				return compare(importance(a), importance(b));
			}
			default: return by_name();
		}
	}

	/** Collect the lines again. */
	void BuildLines()
	{
		/* Vehicles may have been added or sold. */
		if (const Line *line = this->GetSelectedLine(); line != nullptr) this->selected = line->vehicles;

		this->lines.clear();
		this->total = this->total_hints = 0;
		std::map<LineKey, std::vector<const Vehicle *>> groups;
		for (const Vehicle *v : Vehicle::Iterate()) {
			if (v->owner != _local_company || !v->IsPrimaryVehicle() || v->vehstatus.Test(VehState::Crashed)) continue;
			groups[LineKey(v)].push_back(v);
		}
		for (const auto &[key, vehicles] : groups) {
			Line line = BuildLine(vehicles);
			this->total++;
			if (!line.hints.empty()) this->total_hints++;
			/* Keep the selected line, so it does not vanish the moment its problem is solved. */
			bool is_selected = std::ranges::any_of(line.vehicles, [this](VehicleID id) { return std::ranges::find(this->selected, id) != this->selected.end(); });
			if (problems_only && line.hints.empty() && !is_selected) continue;
			this->lines.push_back(std::move(line));
		}
		std::ranges::stable_sort(this->lines, [](const Line &a, const Line &b) { return sort_descending ? CompareLines(b, a) : CompareLines(a, b); });
		if (this->GetSelectedLine() == nullptr) this->selected.clear();

		this->vscroll->SetCount(this->lines.size());
		this->UpdateButtons();
		this->SetDirty();
	}

	/** Update the state of the buttons. */
	void UpdateButtons()
	{
		const Line *line = this->GetSelectedLine();
		this->SetWidgetsDisabledState(line == nullptr, WID_LO_LOCATE, WID_LO_VEHICLES, WID_LO_ORDERS);
		this->SetWidgetDisabledState(WID_LO_ADD, line == nullptr || line->stations < 2);
		this->SetWidgetDisabledState(WID_LO_REMOVE, line == nullptr || GetVehicleToRemove(*line) == nullptr);
		const Vehicle *front = line == nullptr ? nullptr : Vehicle::GetIfValid(line->vehicles.front());
		this->SetWidgetDisabledState(WID_LO_SPACING, front == nullptr || (!line->keep_distance && !CanKeepDistance(front)));
		this->SetWidgetLoweredState(WID_LO_SPACING, line != nullptr && line->keep_distance);
		this->SetWidgetLoweredState(WID_LO_PROBLEMS_ONLY, problems_only);
	}

	/**
	 * Choose the vehicle that is removed next.
	 * @param line The line.
	 * @return A vehicle that is stopped in a depot and can be sold, otherwise the best one to send to a depot,
	 *         or \c nullptr if all of them are already on their way there.
	 */
	static const Vehicle *GetVehicleToRemove(const Line &line)
	{
		const Vehicle *best = nullptr;
		bool best_empty = false;
		for (VehicleID id : line.vehicles) {
			const Vehicle *v = Vehicle::GetIfValid(id);
			if (v == nullptr || v->owner != _local_company || !v->IsPrimaryVehicle() || v->vehstatus.Test(VehState::Crashed)) continue;
			if (v->IsStoppedInDepot()) return v;
			if (v->vehstatus.Test(VehState::Stopped)) continue;
			if (v->current_order.IsType(OT_GOTO_DEPOT) && v->current_order.GetDepotActionType().Test(OrderDepotActionFlag::Halt)) continue;

			bool empty = true;
			for (const Vehicle *u = v; u != nullptr; u = u->Next()) empty &= u->cargo.StoredCount() == 0;
			if (best == nullptr || (empty && !best_empty) || (empty == best_empty && v->age > best->age)) {
				best = v;
				best_empty = empty;
			}
		}
		return best;
	}

	/** Sell a vehicle of the selected line, or send one to a depot. */
	void RemoveVehicle()
	{
		const Line *line = this->GetSelectedLine();
		const Vehicle *v = line == nullptr ? nullptr : GetVehicleToRemove(*line);
		if (v == nullptr) return;

		if (v->IsStoppedInDepot()) {
			Command<Commands::SellVehicle>::Post(GetCmdSellVehMsg(v->type), v->tile, v->index, true, true, ClientID::Invalid);
		} else {
			Command<Commands::SendVehicleToDepot>::Post(GetCmdSendToDepotMsg(v->type), v->index, DepotCommandFlag::DontCancel, VehicleListIdentifier{});
		}
	}

	/**
	 * Callback for the question whether to remove the last vehicle of a line.
	 * @param w The line overview window.
	 * @param confirmed Whether the user agreed.
	 */
	static void RemoveLastCallback(Window *w, bool confirmed)
	{
		if (confirmed) static_cast<LineOverviewWindow *>(w)->RemoveVehicle();
	}

	/**
	 * Get the text about the distance between the vehicles of a line.
	 * @param line The line.
	 * @return The text.
	 */
	static std::string GetSpacingText(const Line &line)
	{
		auto it = std::ranges::find_if(line.vehicles, [](VehicleID id) {
			const Vehicle *v = Vehicle::GetIfValid(id);
			return v != nullptr && v->vehicle_flags.Test(VehicleFlag::KeepDistance);
		});
		if (it == line.vehicles.end()) return {};
		const Vehicle *v = Vehicle::Get(*it);
		if (!CanKeepDistance(v)) return GetString(STR_LINES_DETAILS_SPACING_NO_EFFECT);
		if (line.vehicles.size() < 2) return GetString(STR_LINES_DETAILS_SPACING_SINGLE);
		const LineSpacing spacing = GetLineSpacing(v);
		if (spacing.interval == 0) return GetString(STR_LINES_DETAILS_SPACING_MEASURING, spacing.station);
		return GetString(STR_LINES_DETAILS_SPACING, std::max(1, spacing.interval / Ticks::DAY_TICKS), spacing.station);
	}

	/**
	 * Get the text about the selected line.
	 * @return The text.
	 */
	std::string GetInfoText() const
	{
		const Line *line = this->GetSelectedLine();
		if (line == nullptr) return GetString(this->total == 0 ? STR_LINES_EMPTY : STR_LINES_HELP);

		std::string text = GetString(STR_LINES_DETAILS, line->name, line->vehicles.size(), line->profit_this_year, line->profit_last_year);
		if (!line->shared) text += "\n" + GetString(STR_LINES_DETAILS_NOT_SHARED);
		if (line->keep_distance) text += "\n" + GetSpacingText(*line);
		for (const LineHint &hint : line->hints) text += "\n" + GetHintDetails(*line, hint);
		if (line->hints.empty()) text += "\n" + GetString(STR_LINES_DETAILS_NONE);
		return text;
	}

	std::string GetWidgetString(WidgetID widget, StringID stringid) const override
	{
		if (widget == WID_LO_SUMMARY) return GetString(STR_LINES_SUMMARY, this->total, this->total_hints);
		return this->Window::GetWidgetString(widget, stringid);
	}

	/**
	 * Get the text of a cell.
	 * @param line The line.
	 * @param column The widget with the title of the column.
	 * @return The text.
	 */
	static std::string GetCellText(const Line &line, WidgetID column)
	{
		switch (column) {
			case WID_LO_SORT_NAME: return line.name;
			case WID_LO_SORT_VEHICLES: return GetString(STR_JUST_COMMA, line.vehicles.size());
			case WID_LO_SORT_PROFIT: return GetString(STR_JUST_CURRENCY_LONG, line.profit_last_year);
			case WID_LO_SORT_LOAD: return line.load.has_value() ? GetString(STR_LINES_PERCENT, *line.load) : GetString(STR_LINES_NONE);
			case WID_LO_SORT_WAITING: return line.waiting.has_value() ? GetString(STR_JUST_COMMA, *line.waiting) : GetString(STR_LINES_NONE);
			case WID_LO_SORT_HINT:
				if (line.hints.empty()) return GetString(STR_LINES_NONE);
				if (line.hints.size() == 1) return GetHintText(line.hints.front());
				return GetString(STR_LINES_HINT_MORE, GetHintText(line.hints.front()), line.hints.size() - 1);
			default: NOT_REACHED();
		}
	}

	void DrawWidget(const Rect &r, WidgetID widget) const override
	{
		switch (widget) {
			case WID_LO_LIST: {
				const int text_offset = (this->resize.step_height - GetCharacterHeight(FontSize::Normal)) / 2;
				const VehicleID selected_id = this->GetSelectedLine() == nullptr ? VehicleID::Invalid() : this->GetSelectedLine()->vehicles.front();

				Rect tr = r.Shrink(WidgetDimensions::scaled.framerect).WithHeight(this->resize.step_height);
				auto [first, last] = this->vscroll->GetVisibleRangeIterators(this->lines);
				for (auto it = first; it != last; ++it) {
					const bool is_selected = it->vehicles.front() == selected_id;
					if (is_selected) GfxFillRect(tr, PC_BLACK);

					for (WidgetID column : COLUMNS) {
						const Rect cell = this->GetWidget<NWidgetBase>(column)->GetCurrentRect().Shrink(WidgetDimensions::scaled.framerect.left, 0);
						TextColour colour = is_selected ? TextColour::White : TextColour::Black;
						if (column == WID_LO_SORT_PROFIT && it->profit_last_year < 0) colour = TextColour::Red;
						if (column == WID_LO_SORT_HINT && !it->hints.empty()) colour = IsUrgent(it->hints.front()) ? TextColour::Red : TextColour::Yellow;
						const bool is_number = column != WID_LO_SORT_NAME && column != WID_LO_SORT_HINT;
						DrawString(cell.left, cell.right, tr.top + text_offset, GetCellText(*it, column), colour, is_number ? AlignmentH::End : AlignmentH::Start);
					}
					tr = tr.Translate(0, this->resize.step_height);
				}
				break;
			}

			case WID_LO_INFO:
				DrawStringMultiLineWithClipping(r.left + WidgetDimensions::scaled.framerect.left, r.right - WidgetDimensions::scaled.framerect.right,
						r.top + WidgetDimensions::scaled.framerect.top, r.bottom - WidgetDimensions::scaled.framerect.bottom, this->GetInfoText());
				break;

			default:
				if (widget == sort_column) this->DrawSortButton(widget, sort_descending);
				break;
		}
	}

	void UpdateWidgetSize(WidgetID widget, Dimension &size, const Dimension &padding, Dimension &fill, Dimension &resize) override
	{
		/* Columns have a fixed width, except for the name. */
		auto fit = [&](const std::string &text, bool title) {
			const uint extra = title ? padding.width + Window::SortButtonWidth() : WidgetDimensions::scaled.framerect.Horizontal();
			size.width = std::max(size.width, GetStringBoundingBox(text).width + extra);
		};

		switch (widget) {
			case WID_LO_SUMMARY:
				size.width = std::max(size.width, GetStringBoundingBox(GetString(STR_LINES_SUMMARY, 999, 999)).width + padding.width);
				break;

			case WID_LO_LIST:
				fill.height = resize.height = GetCharacterHeight(FontSize::Normal) + WidgetDimensions::scaled.vsep_normal;
				size.height = std::max(size.height, 6 * resize.height + padding.height);
				break;

			case WID_LO_INFO:
				size.height = INFO_LINES * GetCharacterHeight(FontSize::Normal) + WidgetDimensions::scaled.framerect.Vertical();
				break;

			case WID_LO_SORT_VEHICLES:
				fit(GetString(STR_LINES_COLUMN_VEHICLES), true);
				break;

			case WID_LO_SORT_PROFIT:
				fit(GetString(STR_LINES_COLUMN_PROFIT), true);
				fit(GetString(STR_JUST_CURRENCY_LONG, -999999), false);
				break;

			case WID_LO_SORT_LOAD:
				fit(GetString(STR_LINES_COLUMN_LOAD), true);
				break;

			case WID_LO_SORT_WAITING:
				fit(GetString(STR_LINES_COLUMN_WAITING), true);
				fit(GetString(STR_JUST_COMMA, 99999), false);
				break;

			case WID_LO_SORT_HINT:
				for (LineHintType type = LineHintType::NoOrders; type <= LineHintType::Old; type = static_cast<LineHintType>(to_underlying(type) + 1)) {
					fit(GetString(STR_LINES_HINT_MORE, GetHintText({type, INVALID_TILE, 99}), 9), false);
				}
				break;
		}
	}

	void OnResize() override
	{
		this->vscroll->SetCapacityFromWidget(this, WID_LO_LIST, WidgetDimensions::scaled.framerect.Vertical());
	}

	void OnClick([[maybe_unused]] Point pt, WidgetID widget, int click_count) override
	{
		const Line *line = this->GetSelectedLine();
		const Vehicle *v = line == nullptr ? nullptr : Vehicle::GetIfValid(line->vehicles.front());

		switch (widget) {
			case WID_LO_LIST: {
				auto it = this->vscroll->GetScrolledItemFromWidget(this->lines, pt.y, this, WID_LO_LIST, WidgetDimensions::scaled.framerect.top);
				if (it == this->lines.end()) return;

				const bool same = &*it == line;
				this->selected = it->vehicles;
				if (!same) this->next_hint = 0;
				this->UpdateButtons();
				this->SetDirty();
				if (same && click_count > 1) this->OnClick(pt, WID_LO_VEHICLES, 1);
				break;
			}

			case WID_LO_PROBLEMS_ONLY:
				problems_only = !problems_only;
				this->BuildLines();
				break;

			case WID_LO_LOCATE: {
				if (v == nullptr) return;
				/* Further clicks go through all the places. */
				TileIndex tile = v->tile;
				if (!line->hints.empty()) {
					tile = line->hints[this->next_hint % line->hints.size()].tile;
					this->next_hint++;
				} else if (const Station *st = Station::GetIfValid(line->from); st != nullptr) {
					tile = st->xy;
				}
				if (IsValidTile(tile)) ScrollMainWindowToTile(tile);
				break;
			}

			case WID_LO_VEHICLES:
				if (v == nullptr) return;
				/* There is no list of vehicles with equal orders, but one of all vehicles for a station. */
				if (line->shared) {
					ShowVehicleListWindow(v);
				} else {
					ShowVehicleListWindow(v->owner, v->type, line->from);
				}
				break;

			case WID_LO_ORDERS:
				if (v != nullptr) ShowOrdersWindow(v);
				break;

			case WID_LO_ADD:
				if (v != nullptr) Command<Commands::AddVehicleToLine>::Post(GetCmdBuildVehMsg(v->type), v->index);
				break;

			case WID_LO_SPACING:
				if (v != nullptr) Command<Commands::SetLineSpacing>::Post(STR_ERROR_CAN_T_CHANGE_LINE, v->index, !line->keep_distance);
				break;

			case WID_LO_REMOVE:
				if (line == nullptr) return;
				if (line->vehicles.size() == 1) {
					ShowQuery(GetEncodedString(STR_LINES_CAPTION), GetEncodedString(STR_LINES_REMOVE_LAST_QUERY), this, RemoveLastCallback);
				} else {
					this->RemoveVehicle();
				}
				break;

			default:
				if (std::ranges::find(COLUMNS, widget) == std::end(COLUMNS)) return;
				/* Numbers are mostly interesting from the top, texts from the start. */
				sort_descending = sort_column == widget ? !sort_descending : (widget != WID_LO_SORT_NAME && widget != WID_LO_SORT_HINT);
				sort_column = widget;
				this->BuildLines();
				break;
		}
	}

	/** Follow the game, and show the result of commands. */
	const IntervalTimer<TimerWindow> refresh_interval = {std::chrono::seconds(1), [this](auto) {
		this->BuildLines();
	}};
};

/** Widgets of the line overview window. */
static constexpr std::initializer_list<NWidgetPart> _nested_line_overview_widgets = {
	NWidget(NWID_HORIZONTAL),
		NWidget(WWT_CLOSEBOX, Colours::Grey),
		NWidget(WWT_CAPTION, Colours::Grey), SetStringTip(STR_LINES_CAPTION, STR_TOOLTIP_WINDOW_TITLE_DRAG_THIS),
		NWidget(WWT_SHADEBOX, Colours::Grey),
		NWidget(WWT_DEFSIZEBOX, Colours::Grey),
		NWidget(WWT_STICKYBOX, Colours::Grey),
	EndContainer(),
	NWidget(NWID_HORIZONTAL),
		NWidget(WWT_TEXTBTN, Colours::Grey, WID_LO_PROBLEMS_ONLY), SetStringTip(STR_LINES_PROBLEMS_ONLY, STR_LINES_PROBLEMS_ONLY_TOOLTIP),
		NWidget(WWT_PANEL, Colours::Grey), SetFill(1, 1), SetResize(1, 0),
			NWidget(WWT_TEXT, Colours::Invalid, WID_LO_SUMMARY), SetFill(1, 1), SetResize(1, 0), SetPadding(0, 4, 0, 4), SetAlignment({AlignmentH::End, AlignmentV::Middle}),
		EndContainer(),
	EndContainer(),
	NWidget(NWID_HORIZONTAL),
		NWidget(NWID_VERTICAL),
			NWidget(NWID_HORIZONTAL),
				NWidget(WWT_PUSHTXTBTN, Colours::Grey, WID_LO_SORT_NAME), SetMinimalSize(250, 0), SetFill(1, 0), SetResize(1, 0), SetStringTip(STR_LINES_COLUMN_NAME, STR_TOOLTIP_SORT_ORDER),
				NWidget(WWT_PUSHTXTBTN, Colours::Grey, WID_LO_SORT_VEHICLES), SetStringTip(STR_LINES_COLUMN_VEHICLES, STR_TOOLTIP_SORT_ORDER),
				NWidget(WWT_PUSHTXTBTN, Colours::Grey, WID_LO_SORT_PROFIT), SetStringTip(STR_LINES_COLUMN_PROFIT, STR_TOOLTIP_SORT_ORDER),
				NWidget(WWT_PUSHTXTBTN, Colours::Grey, WID_LO_SORT_LOAD), SetStringTip(STR_LINES_COLUMN_LOAD, STR_LINES_COLUMN_LOAD_TOOLTIP),
				NWidget(WWT_PUSHTXTBTN, Colours::Grey, WID_LO_SORT_WAITING), SetStringTip(STR_LINES_COLUMN_WAITING, STR_LINES_COLUMN_WAITING_TOOLTIP),
				NWidget(WWT_PUSHTXTBTN, Colours::Grey, WID_LO_SORT_HINT), SetStringTip(STR_LINES_COLUMN_HINT, STR_LINES_COLUMN_HINT_TOOLTIP),
			EndContainer(),
			NWidget(WWT_PANEL, Colours::Grey, WID_LO_LIST), SetFill(1, 1), SetResize(1, 1), SetScrollbar(WID_LO_SCROLLBAR), SetToolTip(STR_LINES_LIST_TOOLTIP),
			EndContainer(),
		EndContainer(),
		NWidget(NWID_VSCROLLBAR, Colours::Grey, WID_LO_SCROLLBAR),
	EndContainer(),
	NWidget(WWT_PANEL, Colours::Grey, WID_LO_INFO), SetFill(1, 0), SetResize(1, 0),
	EndContainer(),
	NWidget(NWID_HORIZONTAL),
		NWidget(NWID_HORIZONTAL, NWidContainerFlag::EqualSize),
			NWidget(WWT_PUSHTXTBTN, Colours::Grey, WID_LO_LOCATE), SetFill(1, 0), SetResize(1, 0), SetStringTip(STR_LINES_LOCATE, STR_LINES_LOCATE_TOOLTIP),
			NWidget(WWT_PUSHTXTBTN, Colours::Grey, WID_LO_VEHICLES), SetFill(1, 0), SetResize(1, 0), SetStringTip(STR_LINES_VEHICLES, STR_LINES_VEHICLES_TOOLTIP),
			NWidget(WWT_PUSHTXTBTN, Colours::Grey, WID_LO_ORDERS), SetFill(1, 0), SetResize(1, 0), SetStringTip(STR_LINES_ORDERS, STR_LINES_ORDERS_TOOLTIP),
			NWidget(WWT_TEXTBTN, Colours::Grey, WID_LO_SPACING), SetFill(1, 0), SetResize(1, 0), SetStringTip(STR_LINES_SPACING, STR_LINES_SPACING_TOOLTIP),
			NWidget(WWT_PUSHTXTBTN, Colours::Grey, WID_LO_ADD), SetFill(1, 0), SetResize(1, 0), SetStringTip(STR_LINES_ADD, STR_LINES_ADD_TOOLTIP),
			NWidget(WWT_PUSHTXTBTN, Colours::Grey, WID_LO_REMOVE), SetFill(1, 0), SetResize(1, 0), SetStringTip(STR_LINES_REMOVE, STR_LINES_REMOVE_TOOLTIP),
		EndContainer(),
		NWidget(WWT_RESIZEBOX, Colours::Grey),
	EndContainer(),
};

/** Window definition for the line overview window. */
static WindowDesc _line_overview_desc(
	WindowPosition::Automatic, "line_overview", 680, 300,
	WindowClass::LineOverview, WindowClass::None,
	{},
	_nested_line_overview_widgets
);

/** Open the overview of all lines, or bring it to the front. */
void ShowLineOverview()
{
	AllocateWindowDescFront<LineOverviewWindow>(_line_overview_desc, 0);
}
