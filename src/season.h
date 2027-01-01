/*
 * This file is part of OpenTTD.
 * OpenTTD is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 2.
 * OpenTTD is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
 * See the GNU General Public License for more details. You should have received a copy of the GNU General Public License along with OpenTTD. If not, see <https://www.gnu.org/licenses/old-licenses/gpl-2.0>.
 */

/** @file season.h Seasons in the landscape. They only change what is drawn, never the game itself. */

#ifndef SEASON_H
#define SEASON_H

#include "gfx_type.h"
#include "spriteloader/spriteloader.hpp"
#include "timer/timer_game_calendar.h"

/** Sprites which change their look with the seasons. */
enum class SeasonSprite : uint8_t {
	None, ///< Does not change.
	Ground, ///< Ground of a tile: grass changes its colour and is covered by snow.
	Leaves, ///< Leafy trees beside roads: they change their colour, but have no bare version.
	Conifers, ///< Conifers of a forest industry: they only get some snow.
};

/** Look of the landscape within half a month. */
struct SeasonLook {
	uint8_t snow = 0; ///< Share of the ground covered by snow, in percent.
	uint8_t autumn = 0; ///< Strength of the faded colour of grass, in percent.
	uint8_t spring = 0; ///< Strength of the fresh green, in percent.
	uint8_t turned = 0; ///< Share of leafy trees with coloured leaves, in sixteenths.
	uint8_t bare = 0; ///< Share of leafy trees without leaves, in sixteenths.

	constexpr bool operator==(const SeasonLook &) const = default;
};

static constexpr uint SEASON_STEPS = 24; ///< Number of steps within a year, each is half a month.

uint GetSeasonStep(TimerGameCalendar::Month month, uint8_t day);
const SeasonLook &GetSeasonLook(uint step);

extern SeasonSprite _season_upright_sprites;

bool IsSeasonalTreeSprite(SpriteID sprite);
SpriteID GetSeasonalTreeSprite(SpriteID sprite, uint32_t seed, const SeasonLook &look);

const SeasonLook &GetCurrentSeasonLook();
void UpdateSeason();

void ApplySeasonToSprite(SpriteLoader::SpriteCollection &sprite, ZoomLevels avail, SpriteID id, SeasonSprite type, const SeasonLook &look);

#endif /* SEASON_H */
