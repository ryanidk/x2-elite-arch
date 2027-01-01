-- usage: lua scroll-speed.lua PLUGIN
-- A pretend libinput. It plays strokes to the plug-in as the kernel would and
-- keeps what libinput would believe about each finger.
evdev = { ABS_MT_SLOT = 47, ABS_MT_TRACKING_ID = 57, ABS_MT_POSITION_X = 53, ABS_MT_POSITION_Y = 54, BTN_LEFT = 272 }
local X, Y, SLOT, ID = evdev.ABS_MT_POSITION_X, evdev.ABS_MT_POSITION_Y, evdev.ABS_MT_SLOT, evdev.ABS_MT_TRACKING_ID
local on_device
libinput = { register = function() return 1 end, connect = function(_, _, f) on_device = f end }
dofile(arg[1])

local function pad(properties, axes)
    local p = { slot = 0, kernel = 0, told = {}, seen = {}, id = 0, rewritten = 0 }
    local dev = {}
    function dev:udev_properties() return properties or { ID_INPUT_TOUCHPAD = "1" } end
    function dev:absinfos()
        return axes or { [SLOT] = { maximum = 4 }, [X] = { maximum = 1500, resolution = 12 }, [Y] = { maximum = 1000, resolution = 12 } }
    end
    function dev:connect(_, f) p.handler = f end
    on_device(dev)
    -- fingers: slot -> {x, y}, or false for lifted
    function p:frame(fingers)
        local events = {}
        for s = 0, 4 do
            local f = fingers[s]
            if f ~= nil then
                local k = self.seen[s] or {}
                self.seen[s] = k
                local function add(u, v)
                    if self.kernel ~= s then events[#events + 1] = { usage = SLOT, value = s }; self.kernel = s end
                    events[#events + 1] = { usage = u, value = v }
                end
                if not f then
                    k.down = false
                    add(ID, -1)
                else
                    if not k.down then self.id = self.id + 1; k.down = true; add(ID, self.id) end
                    if k[X] ~= f[1] then k[X] = f[1]; add(X, f[1]) end
                    if k[Y] ~= f[2] then k[Y] = f[2]; add(Y, f[2]) end
                end
            end
        end
        local out = self.handler(self, events, 0)
        if out then self.rewritten = self.rewritten + 1 end
        for _, e in ipairs(out or events) do
            if e.usage == SLOT then self.slot = e.value
            else
                assert(math.type(e.value) == "integer", "whole numbers only")
                self.told[self.slot] = self.told[self.slot] or {}
                self.told[self.slot][e.usage] = e.value
            end
        end
        assert(self.slot == self.kernel, "the plug-in must leave the slot as the kernel has it")
    end
    function p:at(s, axis) return self.told[s][axis] end
    return p
end

local function near(a, b, what) assert(math.abs(a - b) <= 2, string.format("%s: %s, not %s", what, a, b)) end

-- One finger: untouched.
local p = pad()
for i = 0, 50 do p:frame({ [0] = { 300 + 5 * i, 400 } }) end
assert(p:at(0, X) == 550 and p.rewritten == 0, "the pointer is left alone")

-- Scrolling: 2 mm in full, the rest at 0.4, slowly and fast, and back.
for _, step in ipairs({ 1, 20 }) do
    p = pad()
    for i = 0, 400 // step do p:frame({ [0] = { 300, 300 + step * i }, [1] = { 600, 320 + step * i } }) end
    near(p:at(0, Y), 300 + 24 + 0.4 * 376, "first finger")
    near(p:at(1, Y), 320 + 24 + 0.4 * 376, "second finger")
    assert(p:at(0, X) == 300 and p:at(1, X) == 600, "sideways stays")
    local low = p:at(0, Y)
    for i = 400 // step, 0, -1 do p:frame({ [0] = { 300, 300 + step * i }, [1] = { 600, 320 + step * i } }) end
    near(low - p:at(0, Y), 0.4 * 400, "the way back")
end

-- No jump when a finger is lifted or comes back; then in full again.
local y0 = p:at(0, Y)
p:frame({ [1] = false })
assert(p:at(0, Y) == y0, "no jump when lifting")
p:frame({ [0] = { 300, 350 } })
near(p:at(0, Y) - y0, 50, "one finger counts in full again")
p:frame({ [1] = { 600, 320 } })
assert(p:at(1, Y) == 320, "a new finger is where it is, also where the last one was")
p:frame({ [0] = false, [1] = false })
p:frame({ [0] = { 300, 350 } })
assert(p:at(0, Y) == 350 and p:at(0, X) == 300, "after lifting all, the true place")

-- Zooming, and a resting finger beside a moving one.
p = pad()
for i = 0, 100 do p:frame({ [0] = { 700, 500 - 2 * i }, [1] = { 700, 520 + 2 * i } }) end
assert(p:at(0, Y) == 300 and p:at(1, Y) == 720, "zooming stays")
p = pad()
for i = 0, 100 do p:frame({ [0] = { 200, 900 }, [1] = { 500 + 3 * i, 500 } }) end
assert(p:at(0, X) == 200 and p:at(1, X) == 800, "a resting finger and a moving one stay")

-- Three fingers.
p = pad()
for i = 0, 100 do p:frame({ [0] = { 200 + 3 * i, 500 }, [1] = { 500 + 3 * i, 500 }, [2] = { 800 + 3 * i, 500 } }) end
assert(p:at(2, X) == 1100 and p.rewritten == 0, "three fingers stay")

-- Not a touchpad; a touchpad that knows one finger only.
assert(not pad({ ID_INPUT_TOUCHSCREEN = "1" }).handler and not pad(nil, {}).handler, "other devices are left alone")
print("ok")
