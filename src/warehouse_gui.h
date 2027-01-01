/*
 * This file is part of OpenTTD.
 * OpenTTD is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 2.
 * OpenTTD is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
 * See the GNU General Public License for more details. You should have received a copy of the GNU General Public License along with OpenTTD. If not, see <https://www.gnu.org/licenses/old-licenses/gpl-2.0>.
 */

/** @file warehouse_gui.h Functions to open the window to build warehouses. */

#ifndef WAREHOUSE_GUI_H
#define WAREHOUSE_GUI_H

struct Window;

bool HasWarehouses();
void ToggleBuildWarehouseWindow(Window *parent);

#endif /* WAREHOUSE_GUI_H */
