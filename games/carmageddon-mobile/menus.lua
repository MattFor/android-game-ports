module((...), lube.seeall)
-- The display setup of the game, and the changes of the edition. Every page goes through lube.menu_layout and lube.menu_logic.
ui:add_token_replacement("$LAYOUT$", "type_4")
ui:add_token_replacement("$PPI$", "ppi_high")
lube.setup_scaled_ui(1920, 960) -- was 1200 lines: letters and buttons are a quarter larger

-- One unit is 1/960 of the height. A phone is about 420 dp high, so 44 dp are 100 units and 14 dp are 34.
local SIDE, EDGE, TOP = 100, 34, 8
local FRAME_X, FRAME_Y = 66, 14 -- the metal frame of the menus moves in, with the round buttons in its corners

local function set(...)
  local s = {}
  for _, k in ipairs({...}) do s[k] = true end
  return s
end

local function side(a)
  local l = a == anchor.left or a == anchor.top_left or a == anchor.bottom_left
  local r = a == anchor.right or a == anchor.top_right or a == anchor.bottom_right
  local t = a == anchor.top_left or a == anchor.top_right
  local b = a == anchor.bottom_left or a == anchor.bottom_right
  return l and 1 or r and -1 or 0, t and 1 or b and -1 or 0, a == anchor.top
end

-- Items with x or y count from the edge, items with dx or dy from the item before them: those follow.
local function move_in(item)
  if item.id == id.image_frame then
    local w, h = ui:get_di_visible_size()
    item.full_screen, item.w, item.h = nil, w - 2 * FRAME_X, h - 2 * FRAME_Y
  elseif item.screen_anchor then
    local x, y, top = side(item.screen_anchor)
    if item.registration == item.screen_anchor and item.image == image.button_back or item.id == id.back or item.id == id.ok or item.id == id.cancel then
      item.x, item.y = (item.x or 0) + x * FRAME_X, (item.y or 0) + y * FRAME_Y
    else
      if item.x and not item.dx then item.x = item.x + x * SIDE end
      if item.y and not item.dy then item.y = item.y + (top and TOP or y * EDGE) end
    end
  end
end

local function controls()
  if loc.port_moved then return end
  loc.port_moved = true
  local c = loc.hud_controls
  c[id.digital_left], c[id.digital_right] = {195, -240}, {387, -240}
  c[id.digital_accelerate], c[id.digital_brake], c[id.hand_brake] = {-177, -315}, {-177, -111}, {-349, -162}
  c[id.analog_steer], c[id.analog_throttle] = {365, -112}, {-177, -300}
  loc.hud_pratcam.bg_w, loc.hud_pratcam.bg_x, loc.hud_pratcam.bg_y = 285, 120, 120
end

-- Gone: links to accounts and pages that no longer answer, the store page, and the purchases, which only the package from Google Play can make.
local function dead()
  return set(id.rate_us, id.rate_us_free, id.support, id.support_free, id.more_apps, id.facebook, id.facebook_promo, id.twitter,
    id.youtube, id.restore_purchases, id.l_stripey, id.privacy_policy, id.carmageddon_com, id.purchase)
end

-- The pages were made for 1200 lines: what stands behind the lower bar of the frame now comes up, and wide panes end behind its sides.
local function fit(name, item, framed)
  if name:find("select_car", 1, true) and item.id == id.selection then
    item.layout.vertical_spacing, item.h, item.y = 128, 704, -30
  end
  if item.image == image.logo_fade then item.y = item.y + 25 end
  if not framed or name:find("background", 1, true) then return end
  if item.w and item.w > 1750 and item.id ~= id.image_frame then item.w = ui:get_di_visible_width() - 2 * FRAME_X - 40 end
  if item.screen_anchor == anchor.bottom then
    item.y = (item.y or 0) - FRAME_Y
  elseif not item.screen_anchor and item.y and item.y > 270 then
    item.y = 270 + (item.y - 270) * 0.6
  end
end

local function own_page(name, items)
  if name:find("about_us", 1, true) then
    table.insert(items, 1, types.text({text = "MattFor Edition v@VERSION@", font = "hud_score", colour = colour.ps_text, w = 1200, x = 0, y = 215, alignment = text_alignment.centre}))
    -- the red plate with the cup takes the place of the picture for Facebook (assets.py)
    table.insert(items, 1, types.menu_button({id = id.port_kofi, text = "     Support MattFor's ports on Ko-fi", image = image.button1_fb, no_frame = true, w = 1080, h = 150, x = 0, y = 70}))
  elseif name:find("frontend.start_", 1, true) then
    for _, item in ipairs(items) do
      if item.id == id.start or item.id == id.r_stripey then item.x = 0 end
      if item.y == loc.logo.y then item.y = item.y + 40 end
      if item.y == 405 then item.y = 385 end
    end
  elseif name:find("action_replay_movies", 1, true) then -- its list is wider than the frame
    for s = -1, 1, 2 do
      items[#items + 1] = types.tint_box({alpha = 255, w = FRAME_X, h = 960, x = s * (ui:get_di_visible_width() - FRAME_X) / 2, y = 0})
    end
  end
end

local layout = lube.menu_layout
function lube.menu_layout(m)
  layout(m)
  local content, name = m.content, m._NAME
  function m.content(page)
    if page.items then
      local gone, items, framed = dead(), {}, false
      for _, item in ipairs(page.items) do framed = framed or item.id == id.image_frame end
      for _, item in ipairs(page.items) do
        if not gone[item.id or 0] then
          fit(name, item, framed)
          move_in(item)
          items[#items + 1] = item
        end
      end
      own_page(name, items)
      page.items = items
      if name:find("hud", 1, true) then controls() end
    end
    content(page)
  end
end

local logic = lube.menu_logic
function lube.menu_logic(m)
  logic(m)
  if m._NAME == "frontend.about_us" then
    m.on_event[id.port_kofi] = function(_, _, what)
      if what == event.click then game:launch_browser("https://ko-fi.com/mattfor") end
    end
  end
end
