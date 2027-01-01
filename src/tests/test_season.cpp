/*
 * This file is part of OpenTTD.
 * OpenTTD is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 2.
 * OpenTTD is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
 * See the GNU General Public License for more details. You should have received a copy of the GNU General Public License along with OpenTTD. If not, see <https://www.gnu.org/licenses/old-licenses/gpl-2.0>.
 */

/** @file test_season.cpp Tests for the seasons in the landscape. */

#include "../stdafx.h"

#include "../3rdparty/catch2/catch.hpp"

#include "../core/math_func.hpp"
#include "../season.h"

#include "../safeguards.h"

static constexpr SpriteID LEAFY_TREE = 0x628 + 2 * 7 + 3; ///< Grown tree with leaves.
static constexpr SpriteID CONIFER = 0x628 + 3; ///< Grown conifer.

TEST_CASE("Season - steps of the year")
{
	CHECK(GetSeasonStep(0, 1) == 0);
	CHECK(GetSeasonStep(0, 15) == 0);
	CHECK(GetSeasonStep(0, 16) == 1);
	CHECK(GetSeasonStep(11, 31) == SEASON_STEPS - 1);
}

TEST_CASE("Season - look changes gradually and snow stays thin")
{
	for (uint step = 0; step < SEASON_STEPS; step++) {
		CAPTURE(step);
		const SeasonLook &look = GetSeasonLook(step);
		const SeasonLook &next = GetSeasonLook((step + 1) % SEASON_STEPS);
		CHECK(look.snow <= 70);
		CHECK(abs(look.snow - next.snow) <= 25);
		CHECK(abs(look.autumn - next.autumn) <= 25);
		CHECK(abs(look.bare - next.bare) <= 6);
		if (look.snow > 20) CHECK(look.bare >= 14);
	}
	CHECK(GetSeasonLook(GetSeasonStep(6, 1)) == SeasonLook{});
	CHECK(GetSeasonLook(SEASON_STEPS) == SeasonLook{});
}

TEST_CASE("Season - trees")
{
	const SeasonLook &summer = GetSeasonLook(GetSeasonStep(6, 1));
	const SeasonLook &winter = GetSeasonLook(GetSeasonStep(0, 20));
	const SeasonLook &november = GetSeasonLook(GetSeasonStep(10, 20));

	uint bare = 0;
	for (uint32_t seed = 0; seed < 1000; seed++) {
		CHECK(GetSeasonalTreeSprite(LEAFY_TREE, seed, summer) == LEAFY_TREE);
		CHECK(GetSeasonalTreeSprite(LEAFY_TREE, seed, winter) == LEAFY_TREE + 3);
		CHECK(GetSeasonalTreeSprite(LEAFY_TREE + 1, seed, summer) == LEAFY_TREE + 1);
		CHECK(GetSeasonalTreeSprite(LEAFY_TREE + 1, seed, winter) == LEAFY_TREE + 3);
		CHECK(GetSeasonalTreeSprite(CONIFER, seed, winter) == CONIFER);
		CHECK(GetSeasonalTreeSprite(LEAFY_TREE - 1, seed, winter) == LEAFY_TREE - 1);
		CHECK(GetSeasonalTreeSprite(1, seed, winter) == 1);
		if (GetSeasonalTreeSprite(LEAFY_TREE, seed, november) == LEAFY_TREE + 3) bare++;
	}
	CHECK(IsInsideMM(bare, 550, 700));

	/* Once a tree is bare it stays bare until winter. */
	for (uint32_t seed = 0; seed < 1000; seed++) {
		bool was_bare = false;
		for (uint step = GetSeasonStep(8, 1); step < SEASON_STEPS; step++) {
			bool is_bare = GetSeasonalTreeSprite(LEAFY_TREE, seed, GetSeasonLook(step)) == LEAFY_TREE + 3;
			CHECK((is_bare || !was_bare));
			was_bare = is_bare;
		}
	}
}

/**
 * Colour a single sprite of one colour.
 * @param id Number of the sprite.
 * @param type Type of the sprite.
 * @param colour Colour of all pixels.
 * @param look The look of the landscape.
 * @return The pixels.
 */
static std::vector<SpriteLoader::CommonPixel> ColourSprite(SpriteID id, SeasonSprite type, SpriteLoader::CommonPixel colour, const SeasonLook &look)
{
	static constexpr uint SIZE = 128;
	std::vector<SpriteLoader::CommonPixel> pixels(SIZE * SIZE, colour);
	SpriteLoader::SpriteCollection sprite;
	auto &s = sprite[ZoomLevel::Min];
	s.width = s.height = SIZE;
	s.x_offs = s.y_offs = 0;
	s.data = pixels.data();
	ApplySeasonToSprite(sprite, ZoomLevel::Min, id, type, look);
	return pixels;
}

TEST_CASE("Season - colouring of sprites")
{
	static constexpr SpriteLoader::CommonPixel grass{60, 110, 40, 255, 0};
	static constexpr SpriteLoader::CommonPixel tar{90, 90, 95, 255, 0};
	static constexpr SpriteLoader::CommonPixel company{0, 128, 0, 255, 0xC8};
	static constexpr SpriteID ROAD = 1332, GRASS = 3981;
	const SeasonLook &winter = GetSeasonLook(GetSeasonStep(0, 20));

	auto same = [](const SpriteLoader::CommonPixel &a, const SpriteLoader::CommonPixel &b) { return a.r == b.r && a.g == b.g && a.b == b.b && a.m == b.m; };
	auto count = [&](SpriteID id, SeasonSprite type, SpriteLoader::CommonPixel colour, const SeasonLook &look) {
		auto pixels = ColourSprite(id, type, colour, look);
		return std::ranges::count_if(pixels, [&](const auto &p) { return !same(p, colour); });
	};

	CHECK(count(GRASS, SeasonSprite::Ground, grass, GetSeasonLook(GetSeasonStep(6, 1))) == 0);
	CHECK(count(ROAD, SeasonSprite::None, grass, winter) == 0);
	CHECK(count(ROAD, SeasonSprite::Ground, tar, winter) == 0);
	CHECK(count(ROAD, SeasonSprite::Ground, company, winter) == 0);
	CHECK(count(GRASS, SeasonSprite::Ground, tar, winter) > 0);

	/* Snow covers a part of the tile, the rest stays visible. */
	auto pixels = ColourSprite(GRASS, SeasonSprite::Ground, grass, winter);
	auto white = std::ranges::count_if(pixels, [](const auto &p) { return p.b > 150; });
	CHECK(IsInsideMM(white * 100 / std::ssize(pixels), 45, 75));
}
