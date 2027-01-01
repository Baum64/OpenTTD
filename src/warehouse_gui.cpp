/*
 * This file is part of OpenTTD.
 * OpenTTD is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 2.
 * OpenTTD is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
 * See the GNU General Public License for more details. You should have received a copy of the GNU General Public License along with OpenTTD. If not, see <https://www.gnu.org/licenses/old-licenses/gpl-2.0>.
 */

/** @file warehouse_gui.cpp GUI to add warehouses to a station. */

#include "stdafx.h"

#include "command_func.h"
#include "company_func.h"
#include "gfx_func.h"
#include "newgrf_station.h"
#include "rail.h"
#include "sound_func.h"
#include "station_cmd.h"
#include "station_func.h"
#include "station_gui.h"
#include "strings_func.h"
#include "tilehighlight_func.h"
#include "viewport_func.h"
#include "warehouse_gui.h"
#include "window_func.h"
#include "window_gui.h"
#include "zoom_func.h"

#include "widgets/warehouse_widget.h"

#include "table/sprites.h"
#include "table/strings.h"

#include "safeguards.h"

static constexpr int WAREHOUSE_WINDOW_NUMBER = 100; ///< Must differ from all transport types, they use the same window class.
static constexpr uint WAREHOUSE_LOOKS = 4; ///< Number of different buildings.

/** A warehouse the player can choose. */
struct WarehouseLook {
	StationClassID spec_class; ///< Class of the custom station.
	uint16_t spec_index; ///< Index within the class.
};

static uint _warehouse_look = 0; ///< Selected building.
static Axis _warehouse_axis = Axis::X; ///< Selected orientation.

/**
 * Find all warehouses in the active NewGRFs.
 * @return List of buildings, empty when there are none.
 */
static std::vector<WarehouseLook> GetWarehouseLooks()
{
	std::vector<WarehouseLook> looks;
	for (const StationClass &cls : StationClass::Classes()) {
		for (uint i = 0; i < cls.GetSpecCount(); i++) {
			if (IsWarehouseSpec(cls.GetSpec(i)) && looks.size() < WAREHOUSE_LOOKS) looks.emplace_back(cls.Index(), static_cast<uint16_t>(i));
		}
	}
	return looks;
}

/**
 * Check whether the active NewGRFs contain warehouses.
 * @return True iff the player can build them.
 */
bool HasWarehouses()
{
	return !GetWarehouseLooks().empty();
}

/**
 * Get a rail type for the command. It doesn't matter which one, warehouses have no track.
 * @return Any rail type the company can build.
 */
static RailType GetWarehouseRailType()
{
	for (RailType rt : EnumRange(RAILTYPE_END)) {
		if (HasRailTypeAvail(_local_company, rt)) return rt;
	}
	return RAILTYPE_RAIL;
}

/**
 * Callback after building a warehouse. Must be listed in network_command.cpp, like all command callbacks.
 * @param result The result of the command.
 * @param tile The tile of the warehouse.
 */
void CcWarehouse(Commands, const CommandCost &result, TileIndex tile)
{
	if (result.Failed()) return;
	if (_settings_client.sound.confirm) SndPlayTileFx(SND_20_CONSTRUCTION_RAIL, tile);
	if (!_settings_client.gui.persistent_buildingtools) ResetObjectToPlace();
}

/** Window to choose the building and its orientation. It is also the tool to place them. */
struct BuildWarehouseWindow : public PickerWindowBase {
	std::vector<WarehouseLook> looks; ///< The available buildings.
	bool closing = false; ///< Closing the window drops the tool, and dropping the tool closes the window.

	BuildWarehouseWindow(WindowDesc &desc, Window *parent) : PickerWindowBase(desc, parent), looks(GetWarehouseLooks())
	{
		if (_warehouse_look >= this->looks.size()) _warehouse_look = 0;
		this->InitNested(WAREHOUSE_WINDOW_NUMBER);
		for (uint i = static_cast<uint>(this->looks.size()); i < WAREHOUSE_LOOKS; i++) {
			this->DisableWidget(WID_BWH_LOOK_X_FIRST + i);
			this->DisableWidget(WID_BWH_LOOK_Y_FIRST + i);
		}
		this->LowerWidget(GetSelectedWidget());
		SetObjectToPlaceWnd(SPR_CURSOR_RAIL_STATION, PAL_NONE, HT_RECT, this);
	}

	/**
	 * Get the button of the selected building.
	 * @return The widget.
	 */
	static WidgetID GetSelectedWidget()
	{
		return (_warehouse_axis == Axis::X ? WID_BWH_LOOK_X_FIRST : WID_BWH_LOOK_Y_FIRST) + _warehouse_look;
	}

	/**
	 * Check whether a widget shows a building.
	 * @param widget The widget.
	 * @return True iff it is one of the previews.
	 */
	static bool IsLookWidget(WidgetID widget)
	{
		return IsInsideMM(widget, WID_BWH_LOOK_X_FIRST, WID_BWH_LOOK_Y_FIRST + WAREHOUSE_LOOKS);
	}

	void Close(int data = 0) override
	{
		if (this->closing) return;
		this->closing = true;
		this->PickerWindowBase::Close(data);
	}

	void UpdateWidgetSize(WidgetID widget, Dimension &size, [[maybe_unused]] const Dimension &padding, [[maybe_unused]] Dimension &fill, [[maybe_unused]] Dimension &resize) override
	{
		if (IsLookWidget(widget)) {
			size.width = ScaleGUITrad(64) + WidgetDimensions::scaled.fullbevel.Horizontal();
			size.height = ScaleGUITrad(58) + WidgetDimensions::scaled.fullbevel.Vertical();
		}
	}

	std::string GetWidgetString(WidgetID widget, StringID stringid) const override
	{
		if (widget == WID_BWH_COST) return GetString(STR_WAREHOUSE_COST, GetWarehouseBuildCost());
		return this->Window::GetWidgetString(widget, stringid);
	}

	void DrawWidget(const Rect &r, WidgetID widget) const override
	{
		if (!IsLookWidget(widget)) return;

		uint look = (widget - WID_BWH_LOOK_X_FIRST) % WAREHOUSE_LOOKS;
		if (look >= this->looks.size()) return;
		Axis axis = widget < WID_BWH_LOOK_Y_FIRST ? Axis::X : Axis::Y;

		DrawPixelInfo tmp_dpi;
		Rect ir = r.Shrink(WidgetDimensions::scaled.bevel);
		if (FillDrawPixelInfo(&tmp_dpi, ir)) {
			AutoRestoreBackup dpi_backup(_cur_dpi, &tmp_dpi);
			int x = (ir.Width() - ScaleSpriteTrad(64)) / 2 + ScaleSpriteTrad(31);
			int y = (ir.Height() + ScaleSpriteTrad(58)) / 2 - ScaleSpriteTrad(31);
			DrawStationTile(x, y, GetWarehouseRailType(), axis, this->looks[look].spec_class, this->looks[look].spec_index);
		}
	}

	void OnClick([[maybe_unused]] Point pt, WidgetID widget, [[maybe_unused]] int click_count) override
	{
		if (!IsLookWidget(widget)) return;

		this->RaiseWidget(GetSelectedWidget());
		_warehouse_look = (widget - WID_BWH_LOOK_X_FIRST) % WAREHOUSE_LOOKS;
		_warehouse_axis = widget < WID_BWH_LOOK_Y_FIRST ? Axis::X : Axis::Y;
		this->LowerWidget(GetSelectedWidget());
		SndClickBeep();
		this->SetDirty();
	}

	void OnPlaceObject([[maybe_unused]] Point pt, TileIndex tile) override
	{
		VpStartPlaceSizing(tile, _warehouse_axis == Axis::X ? VPM_X_LIMITED : VPM_Y_LIMITED, DDSP_BUILD_STATION);
		VpSetPlaceSizingLimit(_settings_game.station.station_spread);
	}

	void OnPlaceDrag(ViewportPlaceMethod select_method, [[maybe_unused]] ViewportDragDropSelectionProcess select_proc, [[maybe_unused]] Point pt) override
	{
		VpSelectTilesWithMethod(pt.x, pt.y, select_method);
	}

	void OnPlaceMouseUp([[maybe_unused]] ViewportPlaceMethod select_method, [[maybe_unused]] ViewportDragDropSelectionProcess select_proc, [[maybe_unused]] Point pt, TileIndex start_tile, TileIndex end_tile) override
	{
		if (pt.x == -1 || _warehouse_look >= this->looks.size()) return;

		TileArea ta(start_tile, end_tile);
		WarehouseLook look = this->looks[_warehouse_look];
		RailType rt = GetWarehouseRailType();
		Axis axis = _warehouse_axis;
		uint8_t length = static_cast<uint8_t>(axis == Axis::X ? ta.w : ta.h);
		bool adjacent = IsCtrlPressed();

		auto proc = [=](bool test, StationID to_join) -> bool {
			if (test) {
				/* Without a station to join the command fails, but then the player shall choose one. */
				CommandCost ret = Command<Commands::BuildRailStation>::Do(CommandFlagsToDCFlags(GetCommandFlags<Commands::BuildRailStation>()), ta.tile, rt, axis, 1, length, look.spec_class, look.spec_index, StationID::Invalid(), adjacent);
				return ret.Succeeded() || ret.GetErrorMessage() == STR_ERROR_WAREHOUSE_NEEDS_STATION;
			} else {
				return Command<Commands::BuildRailStation>::Post(STR_ERROR_CAN_T_BUILD_WAREHOUSE, CcWarehouse, ta.tile, rt, axis, 1, length, look.spec_class, look.spec_index, to_join, adjacent);
			}
		};

		ShowSelectStationIfNeeded(ta, proc);
	}

	void OnPlaceObjectAbort() override
	{
		this->Close();
	}
};

/** Nested widgets of the window to build warehouses. */
static constexpr std::initializer_list<NWidgetPart> _nested_build_warehouse_widgets = {
	NWidget(NWID_HORIZONTAL),
		NWidget(WWT_CLOSEBOX, Colours::DarkGreen),
		NWidget(WWT_CAPTION, Colours::DarkGreen), SetStringTip(STR_WAREHOUSE_CAPTION, STR_TOOLTIP_WINDOW_TITLE_DRAG_THIS),
	EndContainer(),
	NWidget(WWT_PANEL, Colours::DarkGreen),
		NWidget(NWID_VERTICAL), SetPIP(0, WidgetDimensions::unscaled.vsep_normal, 0), SetPadding(WidgetDimensions::unscaled.picker),
			NWidget(NWID_HORIZONTAL_LTR), SetPIP(0, WidgetDimensions::unscaled.hsep_normal, 0),
				NWidget(WWT_TEXTBTN, Colours::Grey, WID_BWH_LOOK_X_FIRST), SetToolTip(STR_WAREHOUSE_LOOK_TOOLTIP),
				NWidget(WWT_TEXTBTN, Colours::Grey, WID_BWH_LOOK_X_FIRST + 1), SetToolTip(STR_WAREHOUSE_LOOK_TOOLTIP),
				NWidget(WWT_TEXTBTN, Colours::Grey, WID_BWH_LOOK_X_FIRST + 2), SetToolTip(STR_WAREHOUSE_LOOK_TOOLTIP),
				NWidget(WWT_TEXTBTN, Colours::Grey, WID_BWH_LOOK_X_FIRST + 3), SetToolTip(STR_WAREHOUSE_LOOK_TOOLTIP),
			EndContainer(),
			NWidget(NWID_HORIZONTAL_LTR), SetPIP(0, WidgetDimensions::unscaled.hsep_normal, 0),
				NWidget(WWT_TEXTBTN, Colours::Grey, WID_BWH_LOOK_Y_FIRST), SetToolTip(STR_WAREHOUSE_LOOK_TOOLTIP),
				NWidget(WWT_TEXTBTN, Colours::Grey, WID_BWH_LOOK_Y_FIRST + 1), SetToolTip(STR_WAREHOUSE_LOOK_TOOLTIP),
				NWidget(WWT_TEXTBTN, Colours::Grey, WID_BWH_LOOK_Y_FIRST + 2), SetToolTip(STR_WAREHOUSE_LOOK_TOOLTIP),
				NWidget(WWT_TEXTBTN, Colours::Grey, WID_BWH_LOOK_Y_FIRST + 3), SetToolTip(STR_WAREHOUSE_LOOK_TOOLTIP),
			EndContainer(),
			NWidget(WWT_TEXT, Colours::Invalid, WID_BWH_ROOM), SetFill(1, 0), SetStringTip(STR_WAREHOUSE_ROOM),
			NWidget(WWT_TEXT, Colours::Invalid, WID_BWH_COST), SetFill(1, 0),
		EndContainer(),
	EndContainer(),
};

/** Window definition of the window to build warehouses. */
static WindowDesc _build_warehouse_desc(
	WindowPosition::Automatic, {}, 0, 0,
	WindowClass::BuildStation, WindowClass::BuildToolbar,
	WindowDefaultFlag::Construction,
	_nested_build_warehouse_widgets
);

/**
 * Open the window to build warehouses, or close it if it is open already.
 * @param parent The toolbar the window belongs to.
 */
void ToggleBuildWarehouseWindow(Window *parent)
{
	SndClickBeep();
	if (FindWindowById(WindowClass::BuildStation, WAREHOUSE_WINDOW_NUMBER) != nullptr) {
		ResetObjectToPlace();
		return;
	}
	/* Drop the current tool first, this closes the windows that belong to it. */
	ResetObjectToPlace();
	new BuildWarehouseWindow(_build_warehouse_desc, parent);
}
