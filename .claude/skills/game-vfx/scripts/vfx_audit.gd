extends SceneTree
## Plays effects, measures them and saves pictures. It knows nothing about any game:
## the game's own cases file says what to play. Normally started by run_vfx_audit.sh.
## Prints one line per finding, writes findings.json, and exits with 1 when there is
## at least one ERROR, or 2 when the audit could not run.
##
## The cases file is a script with one function:
##   extends RefCounted
##   func run(audit) -> void:
##       audit.backgrounds["grass"] = Color("#6fae4a")
##       audit.sheet("res://effects/fire.json")   # the PNG has the same name
##       await audit.play("explosion", func() -> Node: return Explosion.new(), 0.8, {"lands": 0.2})
##       await audit.play("torch", func() -> Node: return Torch.new(), 3.0, {"loop": true})
##
## play() calls the function once for each background, puts the node in the middle of
## the view and films it for the given seconds. The options are:
##   loop   true when the effect does not end by itself
##   lands  the second at which the hit counts, to check that the effect is strong then

## Limits. A cases file may change them to match its game's rules.
var max_particles := 200
var max_lights := 4
## How strong an effect must be at the moment its hit lands, compared with its strongest.
var min_at_hit := 0.5
## Share of the screen that may flash more than three times in a second (WCAG 2.3.1).
var flash_area := 0.028
## Name -> Color, or a function that returns a node, such as a piece of a real map.
var backgrounds := {"dark": Color("#15171f"), "middle": Color("#6b7466"), "light": Color("#d8d3bd")}

const CAPTURE_EVERY := 2  # frames, at the fixed 60 per second
const CAPTURE_RATE := 60.0 / CAPTURE_EVERY
const HALVINGS := 4  # Measured in cells of 16 x 16 px
const CHANGED := 0.02
const PICTURES := 8

var out_dir := ""
var findings: Array[Dictionary] = []
var checked := 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 3:
		push_error("Usage: -- <out_dir> <W>x<H> <vfx_cases.gd>")
		quit(2)
		return
	var wh := args[1].split("x")
	if wh.size() != 2 or int(wh[0]) < 64 or int(wh[1]) < 64:
		push_error("Size must look like 1280x720, got: " + args[1])
		quit(2)
		return
	var script := load(args[2]) as GDScript
	if script == null or not script.can_instantiate():
		push_error("Cannot load the cases file: " + args[2])
		quit(2)
		return
	out_dir = args[0]
	DirAccess.make_dir_recursive_absolute(out_dir)
	root.mode = Window.MODE_WINDOWED
	root.size = Vector2i(int(wh[0]), int(wh[1]))
	await script.new().run(self)
	if checked == 0:
		push_error("The cases file checked no effects: " + args[2])
		quit(2)
		return
	var errors := findings.filter(func(f: Dictionary) -> bool: return f["level"] == "ERROR").size()
	var file := FileAccess.open(out_dir.path_join("findings.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify(findings, "  "))
	file.close()
	print("AUDIT %d effects, %d errors, %d warnings" % [checked, errors, findings.size() - errors])
	quit(1 if errors > 0 else 0)


func report(level: String, effect: String, rule: String, text: String) -> void:
	findings.append({"level": level, "effect": effect, "rule": rule, "text": text})
	print("%s %s %s: %s" % [level, effect, rule, text])


# --- Effect sheets --------------------------------------------------------------------

## Checks every piece of an effect sheet and saves a picture of its frames.
func sheet(json_path: String) -> void:
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(json_path))
	var picture := _load_image(json_path.get_basename() + ".png")
	var label := json_path.get_file().get_basename()
	if not data is Dictionary or not data.get("pieces") is Dictionary or picture == null:
		checked += 1
		report("ERROR", label, "bad_sheet", "cannot read the JSON or the PNG next to it")
		return
	var used := {}
	for piece: String in data["pieces"]:
		checked += 1
		_check_piece(label, piece, data["pieces"][piece], picture, used)


func _load_image(path: String) -> Image:
	var image: Image = null
	if ResourceLoader.exists(path):
		var texture := load(path) as Texture2D
		image = texture.get_image() if texture else null
	elif FileAccess.file_exists(path):
		image = Image.load_from_file(path)
	if image == null:
		return null
	if image.is_compressed():
		image.decompress()
	image.convert(Image.FORMAT_RGBA8)
	return image


func _numbers(value: Variant, count: int) -> bool:
	return value is Array and value.size() == count \
		and value.all(func(n: Variant) -> bool: return n is float or n is int)


func _check_piece(set_name: String, piece: String, p: Variant, picture: Image, used: Dictionary) -> void:
	var id := "%s/%s" % [set_name, piece]
	if not p is Dictionary or not _numbers(p.get("rect"), 4) or not _numbers(p.get("pivot"), 2) \
			or int(p.get("frames", 1)) < 1 or float(p.get("fps", 1)) <= 0.0:
		report("ERROR", id, "bad_sheet", "needs rect [x, y, w, h], pivot [x, y], frames and fps")
		return
	var cell := Rect2i(p["rect"][0], p["rect"][1], p["rect"][2], p["rect"][3])
	var count := int(p.get("frames", 1))
	var fps := float(p.get("fps", 1))
	var loop := bool(p.get("loop", false))
	var strip := Rect2i(cell.position, Vector2i(cell.size.x * count, cell.size.y))
	if cell.size.x < 1 or cell.size.y < 1 \
			or not Rect2i(Vector2i.ZERO, picture.get_size()).encloses(strip):
		report("ERROR", id, "bad_sheet", "its frames %s do not fit in the %s picture" % [strip, picture.get_size()])
		return
	if not Rect2(Vector2.ZERO, cell.size).has_point(Vector2(p["pivot"][0], p["pivot"][1])):
		report("WARN", id, "bad_sheet", "the pivot is outside the frame")
	for other: String in used:
		if strip.intersects(used[other]):
			report("ERROR", id, "overlap", "shares pixels with " + other)
	used[piece] = strip

	var frames: Array[Image] = []
	var areas: Array[int] = []
	var cut: Array[int] = []
	var empty: Array[int] = []
	for i in count:
		var frame := picture.get_region(Rect2i(cell.position + Vector2i(cell.size.x * i, 0), cell.size))
		frames.append(frame)
		var seen := _visible(frame)
		areas.append(seen["area"])
		if seen["edge"]:
			cut.append(i)
		if seen["area"] == 0 and (loop or i < count - 1):
			empty.append(i)
	var largest: int = areas.max()
	var peak := areas.find(largest)
	if not empty.is_empty():
		report("ERROR", id, "empty_frame", "nothing is drawn in frame %s (from 0)" % [empty])
	if not cut.is_empty():
		report("WARN", id, "cut_off", "touches the edge in frame %s (from 0)" % [cut])
	if not loop and count > 1 and areas[-1] > largest * 0.5:
		report("WARN", id, "pops_off", "the last frame is %d %% of the largest" % roundi(100.0 * areas[-1] / largest))
	if largest > 0:
		for name: String in backgrounds:
			if backgrounds[name] is Color and _readable(frames[peak], backgrounds[name]) < 0.15:
				report("WARN", id, "low_contrast", "hard to see on the %s background" % name)
	print("INFO %s: %d frames, %.2f s, largest at %.2f s" % [id, count, count / fps, peak / fps])
	_save_sheet_picture(id, frames)


func _visible(frame: Image) -> Dictionary:
	var area := 0
	var edge := false
	for y in frame.get_height():
		for x in frame.get_width():
			if frame.get_pixel(x, y).a > 0.1:
				area += 1
				if x == 0 or y == 0 or x == frame.get_width() - 1 or y == frame.get_height() - 1:
					edge = true
	return {"area": area, "edge": edge}


## Share of the drawn pixels with a contrast of at least 2:1 to the background.
func _readable(frame: Image, behind: Color) -> float:
	var drawn := 0
	var clear := 0
	var back := _brightness(behind) + 0.05
	for y in frame.get_height():
		for x in frame.get_width():
			var c := frame.get_pixel(x, y)
			if c.a <= 0.1:
				continue
			drawn += 1
			var front := _brightness(behind.lerp(Color(c, 1.0), c.a)) + 0.05
			if maxf(front, back) / minf(front, back) >= 2.0:
				clear += 1
	return float(clear) / maxi(1, drawn)


func _save_sheet_picture(id: String, frames: Array[Image]) -> void:
	var size := frames[0].get_size()
	var colours := backgrounds.values().filter(func(b: Variant) -> bool: return b is Color)
	if colours.is_empty():
		return
	var page := Image.create_empty(size.x * frames.size(), size.y * colours.size(), false, Image.FORMAT_RGBA8)
	for row in colours.size():
		page.fill_rect(Rect2i(0, row * size.y, page.get_width(), size.y), colours[row])
		for i in frames.size():
			page.blend_rect(frames[i], Rect2i(Vector2i.ZERO, size), Vector2i(i * size.x, row * size.y))
	if page.get_width() < 1000:
		page.resize(page.get_width() * 2, page.get_height() * 2, Image.INTERPOLATE_NEAREST)
	page.save_png(out_dir.path_join("sheet_%s.png" % id.validate_filename().replace("/", "_")))


# --- Effects that run -----------------------------------------------------------------

## Films an effect over every background and measures it.
func play(name: String, make: Callable, seconds: float, options := {}) -> void:
	checked += 1
	var rows: Array = []
	var seen_at_all := false
	for background: String in backgrounds:
		var stage := Node2D.new()
		root.add_child(stage)
		stage.add_child(_background(background))
		await _frames(3)
		var before := _shrink(root.get_texture().get_image())
		var effect: Node = make.call()
		if effect is Node2D:
			effect.position = root.get_visible_rect().size / 2.0
		stage.add_child(effect)
		if background == backgrounds.keys()[0]:
			_count_nodes(name, effect)
		var film: Array[Image] = []
		var cells: Array[Image] = []
		var strength: Array[float] = []
		var box := Rect2i()
		var last := 1  # The last capture that shows anything
		for i in maxi(2, ceili(seconds * CAPTURE_RATE)):
			await _frames(CAPTURE_EVERY)
			var shot := root.get_texture().get_image()
			var small := _shrink(shot)
			var change := _difference(before, small)
			film.append(shot)
			cells.append(small)
			strength.append(change["sum"])
			if change["box"].has_area():
				last = maxi(1, i)
				box = change["box"] if not box.has_area() else box.merge(change["box"])
		# One more moment, so that an effect may free itself on its last frame.
		await _frames(6)
		var left: float = _difference(before, _shrink(root.get_texture().get_image()))["sum"]
		stage.queue_free()
		await _frames(2)

		var id := "%s on %s" % [name, background]
		var flashing := _flashing_area(cells, box)
		if flashing > flash_area:
			report("ERROR", id, "flashes", "more than 3 flashes in a second on %.1f %% of the screen (limit %.1f %%)"
					% [flashing * 100.0, flash_area * 100.0])
		if not box.has_area():
			report("WARN", id, "low_contrast", "cannot be seen on this background")
			continue
		seen_at_all = true
		if not options.get("loop", false) and left > 0.0:
			report("ERROR", id, "never_ends", "still drawn after %.2f s" % seconds)
		var peak := (strength.find(strength.max()) + 1) / CAPTURE_RATE
		if options.has("lands"):
			var at := roundi(float(options["lands"]) * CAPTURE_RATE) - 1
			var share := 0.0
			if at < strength.size():
				share = strength[maxi(0, at)] / strength.max()
			if share < min_at_hit:
				report("WARN", id, "off_beat", "only %d %% of full strength when the hit lands at %.2f s (strongest at %.2f s)"
						% [roundi(share * 100.0), options["lands"], peak])
		print("INFO %s: strongest at %.2f s, drawn in %d x %d px" % [id, peak, box.size.x * 16, box.size.y * 16])
		rows.append({"film": film.slice(0, last + 1), "box": box})
	if not seen_at_all:
		report("ERROR", name, "not_visible", "nothing was drawn in %.2f s" % seconds)
		return
	_save_film(name, rows)


func _background(name: String) -> Node:
	if backgrounds[name] is Callable:
		return backgrounds[name].call()
	var rect := ColorRect.new()
	rect.color = backgrounds[name]
	rect.size = root.get_visible_rect().size
	return rect


func _frames(count: int) -> void:
	for i in count:
		await process_frame
	await RenderingServer.frame_post_draw


func _count_nodes(name: String, effect: Node) -> void:
	var particles := 0
	var lights := 0
	for node: Node in [effect] + effect.find_children("*", "", true, false):
		if node is CPUParticles2D or node is GPUParticles2D:
			particles += node.amount
		elif node is Light2D:
			lights += 1
	if particles > max_particles:
		report("WARN", name, "too_many_particles", "%d, the limit is %d" % [particles, max_particles])
	if lights > max_lights:
		report("WARN", name, "too_many_lights", "%d, the limit is %d" % [lights, max_lights])


func _shrink(shot: Image) -> Image:
	var small := shot.duplicate() as Image
	small.convert(Image.FORMAT_RGBF)
	for i in HALVINGS:
		small.shrink_x2()
	return small


func _difference(before: Image, after: Image) -> Dictionary:
	var sum := 0.0
	var box := Rect2i()
	for y in before.get_height():
		for x in before.get_width():
			var a := before.get_pixel(x, y)
			var b := after.get_pixel(x, y)
			var change := maxf(absf(a.r - b.r), maxf(absf(a.g - b.g), absf(a.b - b.b)))
			if change > CHANGED:
				sum += change
				var here := Rect2i(x, y, 1, 1)
				box = here if not box.has_area() else box.merge(here)
	return {"sum": sum, "box": box}


func _brightness(c: Color) -> float:
	var l := c.srgb_to_linear()
	return 0.2126 * l.r + 0.7152 * l.g + 0.0722 * l.b


## Share of the screen that flashes more than three times within any second.
func _flashing_area(cells: Array[Image], box: Rect2i) -> float:
	var count := 0
	for y in range(box.position.y, box.end.y):
		for x in range(box.position.x, box.end.x):
			var bright: Array[float] = []
			var red: Array[float] = []
			for cell in cells:
				var c := cell.get_pixel(x, y)
				bright.append(_brightness(c))
				var l := c.srgb_to_linear()
				var saturated := l.r / maxf(0.0001, l.r + l.g + l.b) >= 0.8
				red.append(maxf(0.0, l.r - l.g - l.b) * 320.0 if saturated else 0.0)
			if _too_often(_swings(bright, 0.1, 0.8)) or _too_often(_swings(red, 20.0, INF)):
				count += 1
	return float(count) / (cells[0].get_width() * cells[0].get_height())


## The captures at which the value turned by at least `step`, with the lower side
## below `dark`. Two swings in opposite directions make one flash.
func _swings(values: Array[float], step: float, dark: float) -> Array[int]:
	var found: Array[int] = []
	var low := values[0]
	var high := values[0]
	var direction := 0  # 1 after a rise, -1 after a fall, 0 before the first swing
	for i in values.size():
		var v := values[i]
		low = minf(low, v)
		high = maxf(high, v)
		if direction <= 0 and v - low >= step and low < dark:
			found.append(i)
			direction = 1
			high = v
		elif direction >= 0 and high - v >= step and v < dark:
			found.append(i)
			direction = -1
			low = v
	return found


func _too_often(swings: Array[int]) -> bool:
	# Eight swings are four flashes, one more than allowed.
	for i in range(7, swings.size()):
		if swings[i] - swings[i - 7] < CAPTURE_RATE:
			return true
	return false


## One row per background, with evenly spaced moments cropped to the effect.
func _save_film(name: String, rows: Array) -> void:
	var box: Rect2i = rows[0]["box"]
	for row: Dictionary in rows:
		box = box.merge(row["box"])
	var crop := Rect2i(box.position * 16, box.size * 16).grow(16)
	crop = crop.intersection(Rect2i(Vector2i.ZERO, rows[0]["film"][0].get_size()))
	var page := Image.create_empty(crop.size.x * PICTURES, crop.size.y * rows.size(), false, Image.FORMAT_RGBA8)
	for r in rows.size():
		var film: Array = rows[r]["film"]
		for i in PICTURES:
			var shot: Image = film[roundi(i * (film.size() - 1) / float(PICTURES - 1))]
			shot.convert(Image.FORMAT_RGBA8)
			page.blit_rect(shot, crop, Vector2i(i * crop.size.x, r * crop.size.y))
	if page.get_width() > 4096:
		page.resize(4096, maxi(1, page.get_height() * 4096 / page.get_width()), Image.INTERPOLATE_LANCZOS)
	page.save_png(out_dir.path_join("play_%s.png" % name.validate_filename().replace(" ", "_")))
