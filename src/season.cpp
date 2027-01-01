/*
 * This file is part of OpenTTD.
 * OpenTTD is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 2.
 * OpenTTD is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
 * See the GNU General Public License for more details. You should have received a copy of the GNU General Public License along with OpenTTD. If not, see <https://www.gnu.org/licenses/old-licenses/gpl-2.0>.
 */

/** @file season.cpp Seasons in the landscape. They only change what is drawn, never the game itself. */

#include "stdafx.h"

#include "season.h"
#include "core/bitmath_func.hpp"
#include "gfx_func.h"
#include "landscape_type.h"
#include "openttd.h"
#include "palette_func.h"
#include "settings_type.h"
#include "spritecache.h"
#include "tree_map.h"

#include "table/sprites.h"

#include "safeguards.h"

/** First sprite of the trees of the temperate landscape. */
static constexpr SpriteID SEASON_TREE_BEGIN = 0x628;
/** Sprite after the last tree of the temperate landscape. */
static constexpr SpriteID SEASON_TREE_END = 0x6B4;
/** Number of sprites of each kind of tree: one for each growth stage. */
static constexpr uint SEASON_TREE_STAGES = to_underlying(TreeGrowthStage::Dead) + 1;
/** Kinds of trees which are conifers. */
static constexpr uint32_t SEASON_CONIFERS = 1U << 0 | 1U << 1 | 1U << 3 | 1U << 6 | 1U << 10 | 1U << 15 | 1U << 17 | 1U << 18 | 1U << 19;
/** Kinds of trees whose grown sprite is coloured all the year. */
static constexpr uint32_t SEASON_ALWAYS_TURNED = 1U << 9 | 1U << 13;

/** Look of the landscape for each half of a month, the snow stays thin enough to see the grass. */
static constexpr std::array<SeasonLook, SEASON_STEPS> _season_looks{{
	/* snow, autumn, spring, turned, bare */
	{55, 70,   0,  0, 16}, {62, 70,   0,  0, 16}, // January
	{62, 70,   0,  0, 16}, {45, 65,   0,  0, 16}, // February
	{22, 55,   0,  0, 16}, { 6, 40,  15,  0, 13}, // March
	{ 0, 20,  50,  0,  7}, { 0,  0,  90,  0,  2}, // April
	{ 0,  0, 100,  0,  0}, { 0,  0,  65,  0,  0}, // May
	{ 0,  0,  30,  0,  0}, { 0,  0,   0,  0,  0}, // June
	{ 0,  0,   0,  0,  0}, { 0,  0,   0,  0,  0}, // July
	{ 0,  0,   0,  0,  0}, { 0, 10,   0,  0,  0}, // August
	{ 0, 20,   0,  1,  0}, { 0, 40,   0,  5,  0}, // September
	{ 0, 65,   0, 11,  0}, { 0, 90,   0, 16,  1}, // October
	{ 0, 100,  0, 16,  5}, { 0, 90,   0, 16, 10}, // November
	{18, 80,   0, 16, 14}, {40, 75,   0,  0, 16}, // December
}};

static constexpr uint SEASON_NONE = SEASON_STEPS; ///< Step for a landscape without seasons.
static uint _season_step = SEASON_NONE; ///< Step the cached sprites belong to.

SeasonSprite _season_upright_sprites = SeasonSprite::None; ///< How the sprites above the ground of the currently drawn tile change.

/**
 * Get the step of the year a day belongs to.
 * @param month Month, starting with 0.
 * @param day Day of the month, starting with 1.
 * @return Step within the year.
 */
uint GetSeasonStep(TimerGameCalendar::Month month, uint8_t day)
{
	return month * 2 + (day > 15 ? 1 : 0);
}

/**
 * Get the look of the landscape.
 * @param step Step within the year. Any other value is a landscape without seasons.
 * @return The look.
 */
const SeasonLook &GetSeasonLook(uint step)
{
	static constexpr SeasonLook no_season{};
	return step < SEASON_STEPS ? _season_looks[step] : no_season;
}

/**
 * Get the look of the landscape which is currently drawn.
 * @return The look.
 */
const SeasonLook &GetCurrentSeasonLook()
{
	return GetSeasonLook(_season_step);
}

/** Follow the calendar, the setting and the game mode. When the look changes, everything affected gets drawn again. */
void UpdateSeason()
{
	uint step = SEASON_NONE;
	if (_settings_client.gui.seasons && _game_mode == GameMode::Normal && _settings_game.game_creation.landscape == LandscapeType::Temperate) {
		TimerGameCalendar::YearMonthDay ymd = TimerGameCalendar::ConvertDateToYMD(TimerGameCalendar::date);
		step = GetSeasonStep(ymd.month, ymd.day);
	}
	if (step == _season_step) return;

	bool changed = GetSeasonLook(step) != GetCurrentSeasonLook();
	_season_step = step;
	if (!changed) return;

	GfxClearSeasonalSpriteCache();
	MarkWholeScreenDirty();
}

/**
 * Is a sprite one of the trees which change with the seasons?
 * @param sprite The sprite.
 * @return \c true iff it is a tree of the temperate landscape.
 */
bool IsSeasonalTreeSprite(SpriteID sprite)
{
	return IsInsideMM(sprite, SEASON_TREE_BEGIN, SEASON_TREE_END);
}

/**
 * Select the sprite of a tree, for which the base graphics already have coloured and bare versions.
 * @param sprite The sprite of the tree for its growth stage.
 * @param seed Any number that stays the same for this tree, as not all trees change at the same time.
 * @param look Look of the landscape.
 * @return The sprite to draw.
 */
SpriteID GetSeasonalTreeSprite(SpriteID sprite, uint32_t seed, const SeasonLook &look)
{
	if (look == SeasonLook{} || !IsSeasonalTreeSprite(sprite)) return sprite;

	const uint kind = (sprite - SEASON_TREE_BEGIN) / SEASON_TREE_STAGES;
	const SpriteID base = SEASON_TREE_BEGIN + kind * SEASON_TREE_STAGES;
	const TreeGrowthStage stage = static_cast<TreeGrowthStage>(sprite - base);
	/* Small trees are not bare in any base graphics, their leaves only change the colour. */
	if (HasBit(SEASON_CONIFERS, kind) || stage < TreeGrowthStage::Grown) return sprite;

	const uint32_t hash = seed * 2654435761U;
	if (GB(hash, 28, 4) < look.bare) return base + to_underlying(TreeGrowthStage::Dead);
	if (stage != TreeGrowthStage::Grown) return sprite;
	if (GB(hash, 24, 4) < look.turned) return base + to_underlying(GB(hash, 20, 4) < 11 ? TreeGrowthStage::Dying2 : TreeGrowthStage::Dying1);
	if (HasBit(SEASON_ALWAYS_TURNED, kind)) return base + to_underlying(TreeGrowthStage::Growing3);
	return sprite;
}

/** Pattern of the snow on a flat tile. It continues seamlessly on the neighbouring tiles. */
class SnowPattern {
	static constexpr uint SIZE = 128; ///< Length of the edges of a tile within the pattern.
	std::array<uint8_t, SIZE * SIZE> order{}; ///< For each position the coverage at which it gets snow, evenly distributed.

	static constexpr uint32_t Hash(uint32_t x, uint32_t y, uint32_t cells)
	{
		uint32_t h = (x % cells) * 374761393U + (y % cells) * 668265263U + cells * 2246822519U;
		h = (h ^ (h >> 13)) * 1274126177U;
		return (h ^ (h >> 16)) & 0xFFFF;
	}

public:
	SnowPattern()
	{
		std::array<uint32_t, SIZE * SIZE> noise{};
		/* Number of cells along the edge and weight. Large cells stay weak, otherwise every tile looks recognisably the same. */
		for (auto [cells, weight] : {std::pair<uint, uint>{8, 3}, {16, 4}, {32, 3}, {64, 1}}) {
			const uint length = SIZE / cells;
			for (uint y = 0; y < SIZE; y++) {
				for (uint x = 0; x < SIZE; x++) {
					const uint cx = x / length, cy = y / length, fx = x % length, fy = y % length;
					const uint32_t top = Hash(cx, cy, cells) * (length - fx) + Hash(cx + 1, cy, cells) * fx;
					const uint32_t bottom = Hash(cx, cy + 1, cells) * (length - fx) + Hash(cx + 1, cy + 1, cells) * fx;
					noise[y * SIZE + x] += (top / length * (length - fy) + bottom / length * fy) / length * weight;
				}
			}
		}

		std::vector<uint16_t> sorted(noise.size());
		std::iota(sorted.begin(), sorted.end(), 0);
		std::ranges::sort(sorted, [&noise](uint16_t a, uint16_t b) { return noise[a] != noise[b] ? noise[a] < noise[b] : a < b; });
		for (size_t i = 0; i < sorted.size(); i++) this->order[sorted[i]] = static_cast<uint8_t>(i * 256 / sorted.size());
	}

	/**
	 * Get how much snow a pixel has.
	 * @param x Horizontal position from the northern corner of the tile, for the most detailed zoom level.
	 * @param y Vertical position from the northern corner of the tile, for the most detailed zoom level.
	 * @param coverage Share of the tile covered by snow, in percent.
	 * @return 0 for none to 1 for only snow.
	 */
	float Get(int x, int y, uint coverage) const
	{
		const uint a = static_cast<uint>(x / 2 + y) % SIZE, b = static_cast<uint>(x / 2 - y) % SIZE;
		return std::clamp(coverage * 0.019f - this->order[a * SIZE + b] * 0.0038f, 0.0f, 1.0f);
	}
};

/** Colour of a pixel while it is calculated. */
struct SeasonColour {
	float r, g, b; ///< Parts of the colour, from 0 to 255.

	float Luminance() const { return this->r * 0.35f + this->g * 0.5f + this->b * 0.15f; }

	/**
	 * Blend with another colour.
	 * @param other The other colour.
	 * @param share Share of the other colour.
	 * @return The mixed colour.
	 */
	SeasonColour Blend(const SeasonColour &other, float share) const
	{
		return {std::lerp(this->r, other.r, share), std::lerp(this->g, other.g, share), std::lerp(this->b, other.b, share)};
	}
};

/**
 * Get the visible colour of a pixel, also if it only has an index into the palette.
 * @param pixel The pixel.
 * @return The colour, or \c std::nullopt if the pixel must stay, as it is a company colour or animated.
 */
static std::optional<SeasonColour> GetPixelColour(const SpriteLoader::CommonPixel &pixel)
{
	if (pixel.m == 0) return SeasonColour(pixel.r, pixel.g, pixel.b);
	if (IsInsideMM(pixel.m, 0xC6, 0xCE) || pixel.m >= PALETTE_ANIM_START) return std::nullopt;

	const Colour colour = _cur_palette.palette[pixel.m];
	const uint8_t brightness = std::max({pixel.r, pixel.g, pixel.b});
	const float factor = brightness == 0 ? 1.0f : brightness / 128.0f;
	return SeasonColour(std::min(colour.r * factor, 255.0f), std::min(colour.g * factor, 255.0f), std::min(colour.b * factor, 255.0f));
}

/**
 * Colour a sprite for the season. Must only be used when the sprite is encoded for a 32bpp blitter.
 * @param sprite The loaded sprite.
 * @param avail Zoom levels the sprite is loaded for.
 * @param id Number of the sprite.
 * @param type What the sprite shows. Trees are recognised by their number.
 * @param look Look of the landscape.
 */
void ApplySeasonToSprite(SpriteLoader::SpriteCollection &sprite, ZoomLevels avail, SpriteID id, SeasonSprite type, const SeasonLook &look)
{
	static const SnowPattern snow_pattern;

	const bool tree = IsSeasonalTreeSprite(id);
	if ((type == SeasonSprite::None && !tree) || look == SeasonLook{}) return;

	const uint kind = tree ? (id - SEASON_TREE_BEGIN) / SEASON_TREE_STAGES : 0;
	const bool conifer = tree ? HasBit(SEASON_CONIFERS, kind) : type == SeasonSprite::Conifers;
	const bool foliage = tree || type != SeasonSprite::Ground;
	/* Coloured and bare trees already have the right colours. */
	if (tree && !conifer && (id - SEASON_TREE_BEGIN) % SEASON_TREE_STAGES > to_underlying(TreeGrowthStage::Grown)) return;
	/* On open land the snow covers everything, elsewhere only the green parts: roads, tracks and yards are cleared. */
	const bool open_land = !foliage && IsInsideMM(id, SPR_FLAT_BARE_LAND, SPR_FARMLAND_HAYPACKS + 19);

	const float autumn = look.autumn / 100.0f, spring = look.spring / 100.0f;
	const float leaves_turned = std::max(look.turned, look.bare) / 16.0f, leaves_gone = look.bare / 16.0f;
	/* Trees have no snow pattern, so a little snow is enough to see it. */
	const float snow_on_trees = std::min(look.snow / 50.0f, 1.0f);

	for (ZoomLevel zoom : avail) {
		auto &s = sprite[zoom];
		/* How many pixels are visible directly above, for the snow on the top of trees. */
		std::vector<uint16_t> depth(foliage ? s.width : 0);
		SpriteLoader::CommonPixel *pixel = s.data;
		for (int y = 0; y < static_cast<int>(s.height); y++) {
			for (int x = 0; x < static_cast<int>(s.width); x++, pixel++) {
				if (pixel->a == 0) {
					if (foliage) depth[x] = 0;
					continue;
				}
				if (foliage) depth[x]++;

				const std::optional<SeasonColour> original = GetPixelColour(*pixel);
				if (!original.has_value()) continue;

				SeasonColour c = *original;
				const float highest = std::max({c.r, c.g, c.b}), lowest = std::min({c.r, c.g, c.b});
				const bool green = c.g == highest && highest - lowest > highest * 0.16f && c.g >= c.b * 1.15f;
				if (!green && !open_land && !foliage) continue;

				const float lum = c.Luminance();
				if (foliage) {
					if (green && !conifer) {
						c = c.Blend({c.r * 1.15f + 12, c.g * 1.16f + 8, c.b * 1.05f}, spring);
						c = c.Blend({lum * 1.55f, lum * 0.98f, lum * 0.32f}, leaves_turned * 0.8f);
						c = c.Blend({lum * 1.05f, lum * 0.92f, lum * 0.75f}, leaves_gone * 0.9f);
					}
					if (snow_on_trees > 0) {
						const bool on_top = depth[x] <= (zoom == ZoomLevel::Min ? 3 : 2);
						const bool speckle = GB(static_cast<uint32_t>(y * s.width + x) * 2654435761U, 27, 5) < 5 && lum > 60.0f;
						if (green && conifer) c = c.Blend({c.r * 0.85f, c.g * 0.88f, c.b * 1.05f}, snow_on_trees);
						if (on_top || (speckle && green)) c = c.Blend({225, 232, 242}, (conifer ? 0.7f : 0.45f) * snow_on_trees);
					}
				} else {
					if (green) {
						c = c.Blend({c.r * 1.10f, c.g * 1.14f, c.b * 0.95f}, spring);
						c = c.Blend({lum * 1.25f, lum * 1.10f, lum * 0.50f}, autumn * 0.42f);
					}
					if (look.snow > 0) {
						const int shift = to_underlying(zoom);
						const float snow = snow_pattern.Get((x + s.x_offs) << shift, (y + s.y_offs) << shift, look.snow);
						/* The brightness of the ground stays visible, so slopes do not look flat. */
						const float shade = std::min(1.0f, 0.80f + lum / 255.0f * 0.50f);
						c = c.Blend({234 * shade, 239 * shade, 247 * shade}, snow * 0.90f);
					}
				}

				pixel->r = static_cast<uint8_t>(std::clamp(c.r, 1.0f, 255.0f));
				pixel->g = static_cast<uint8_t>(std::clamp(c.g, 1.0f, 255.0f));
				pixel->b = static_cast<uint8_t>(std::clamp(c.b, 1.0f, 255.0f));
				pixel->m = 0;
			}
		}
	}
}
