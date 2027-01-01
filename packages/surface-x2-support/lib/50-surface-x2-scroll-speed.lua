-- Slower two-finger scrolling on touchpads, as Omarchy's scroll_factor. GNOME has
-- no such setting that works: it ignores its own "scroll-speed".
-- To change it, copy this file to /etc/libinput/plugins, edit the number, and log
-- in again. 1 is GNOME's own speed.
local FACTOR = 0.4

-- libinput waits for some movement before it scrolls. So that this does not take
-- longer, the first millimetres count in full.
local FREE_MM = 2

-- Only the movement that both fingers share is made smaller. Zooming, a resting
-- finger, and gestures with more fingers stay as they are, and so does the pointer.
local AXES = { evdev.ABS_MT_POSITION_X, evdev.ABS_MT_POSITION_Y }

local function shared(a, b)
    if a > 0 and b > 0 then return math.min(a, b) end
    if a < 0 and b < 0 then return math.max(a, b) end
    return 0
end

local function new_device(device)
    local info = device:absinfos()
    if not device:udev_properties()["ID_INPUT_TOUCHPAD"] or not info[evdev.ABS_MT_SLOT] then return end

    local free = {}
    for _, axis in ipairs(AXES) do
        if not info[axis] then return end
        local resolution = info[axis].resolution or 0
        free[axis] = FREE_MM * (resolution > 0 and resolution or 12)
    end

    -- For each slot, which is a finger's place in the list: where the finger is
    -- ("raw"), what libinput was told ("sent"), and while it is down, where it was
    -- when the number of fingers changed ("from") and how far off it was told then.
    -- A place that stays the same is not repeated, not even for the next finger.
    local slots, slot, pair, passed = {}, 0, nil, {}

    local function frame(_, events)
        local landed, changed = {}, false
        local before = {}
        for s, f in pairs(slots) do
            before[s] = { [AXES[1]] = f.raw[AXES[1]], [AXES[2]] = f.raw[AXES[2]] }
        end
        for _, e in ipairs(events) do
            if e.usage == evdev.ABS_MT_SLOT then
                slot = e.value
            elseif e.usage == evdev.ABS_MT_TRACKING_ID or free[e.usage] then
                slots[slot] = slots[slot] or { raw = {}, sent = {}, from = {}, off = {} }
                before[slot] = before[slot] or {}
                if free[e.usage] then
                    slots[slot].raw[e.usage] = e.value
                else
                    slots[slot].down = e.value >= 0
                    landed[slot] = slots[slot].down
                    changed = true
                end
            end
        end

        if changed then
            pair, passed = {}, {}
            for s, f in pairs(slots) do
                if f.down then
                    pair[#pair + 1] = f
                    for _, axis in ipairs(AXES) do
                        f.from[axis] = landed[s] and f.raw[axis] or before[s][axis]
                        f.off[axis] = not landed[s] and f.sent[axis] and f.sent[axis] - before[s][axis] or 0
                    end
                end
            end
            if #pair ~= 2 then pair = nil end
        end

        local different = false
        local want = {}
        for s, f in pairs(slots) do
            want[s] = {}
            for _, axis in ipairs(AXES) do
                local less = 0
                if f.down and pair and pair[1].from[axis] and pair[2].from[axis] then
                    local both = shared(pair[1].raw[axis] - pair[1].from[axis], pair[2].raw[axis] - pair[2].from[axis])
                    if not passed[axis] and math.abs(both) > free[axis] then
                        passed[axis] = both > 0 and free[axis] or -free[axis]
                    end
                    if passed[axis] then less = (1 - FACTOR) * (both - passed[axis]) end
                end
                if f.raw[axis] then
                    -- A finger that is up stays where libinput last saw it.
                    want[s][axis] = f.down and math.floor(f.raw[axis] + (f.off[axis] or 0) - less + 0.5) or f.sent[axis] or f.raw[axis]
                    different = different or want[s][axis] ~= f.raw[axis] or (f.sent[axis] or want[s][axis]) ~= (before[s][axis] or want[s][axis])
                end
            end
        end
        if not different then
            for s, f in pairs(slots) do f.sent = want[s] end
            return nil
        end

        -- The same events without the places, then the places that are new.
        local out = {}
        for _, e in ipairs(events) do
            if not free[e.usage] then out[#out + 1] = e end
        end
        local current = slot
        for s, f in pairs(slots) do
            for _, axis in ipairs(AXES) do
                if want[s][axis] and want[s][axis] ~= f.sent[axis] then
                    if current ~= s then
                        out[#out + 1] = { usage = evdev.ABS_MT_SLOT, value = s }
                        current = s
                    end
                    out[#out + 1] = { usage = axis, value = want[s][axis] }
                end
            end
            f.sent = want[s]
        end
        if current ~= slot then out[#out + 1] = { usage = evdev.ABS_MT_SLOT, value = slot } end
        return out
    end

    device:connect("evdev-frame", frame)
end

libinput:register({ 1 })
libinput:connect("new-evdev-device", new_device)
