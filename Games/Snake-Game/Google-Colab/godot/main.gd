extends Node2D
## Ekrandaki oyun: yılanı yapay zekâ (brain.json) ya da sen oynarsın; altta yapay zekânın beyni canlı çizilir.
## Oyun "-- --train" ile açılırsa ekran yerine eğitim köprüsünü (trainer.gd) çalıştırır.

const Snake = preload("res://snake_game.gd")
const Brain = preload("res://brain.gd")
const NetView = preload("res://net_view.gd")

const BG := Color("#0b0b0e")
const BOARD := Color("#000000")
const GRID := Color("#33333a")
const SNAKE := Color("#4fbf3f")
const HEAD := Color("#8fe86a")
const FOOD := Color("#e5383b")
const TEXT := Color("#f2f2f5")
const MUTED := Color("#8e8e98")
const BUTTON := Color("#1d1d23")
const BUTTON_HOVER := Color("#2a2a33")

enum Mode { AI, HUMAN }

var game = Snake.new()
var brain = Brain.new()
var net = NetView.new()
var mode := Mode.AI
var speed := 1  # yapay zekâ hız çarpanı
var tick := 0.0
var over_time := 0.0
var waiting := false  # insan modunda ilk yön seçilene kadar yılan durur
var games_played := 0
var best := {Mode.AI: 0, Mode.HUMAN: 0}
var queued: Array[Vector2i] = []  # insanın sıradaki dönüşleri
var touch_start := Vector2.ZERO
var swiped := false
var board_rect := Rect2()
var ui: CanvasLayer  # butonlar ve yazılar
var legend_rect := Rect2()

var info: Array[Label] = []  # oyun sayısı, skor, kalan hamle
var status: Label
var btn_ai: Button
var btn_human: Button
var btn_speed: Button


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if "--train" in args:
		set_process(false)
		net.free()  # eğitimde ekran yok
		preload("res://trainer.gd").new().run(args)
		get_tree().quit()
		return
	game.rng.randomize()
	net.input_names = Snake.OBS_NAMES
	net.output_names = Snake.ACTION_NAMES
	add_child(net)
	_build_ui()
	_load_brain()
	get_viewport().size_changed.connect(_layout)
	_layout()
	_start(Mode.AI)


func _process(delta: float) -> void:
	if not game.alive:
		over_time += delta
		if mode == Mode.AI and over_time > 1.2:
			_start(Mode.AI)
		return
	if waiting:
		return
	tick += delta
	var period := 1.0 / (7.0 if mode == Mode.HUMAN else 8.0 * speed)
	while tick >= period and game.alive:
		tick -= period
		_advance()


func _advance() -> void:
	var ai_move := _think()  # yapay zekânın seçimi; sen oynarken de ne yapardı diye çizilir
	var d: Vector2i = game.dir
	if mode == Mode.AI:
		d = game.turn(maxi(ai_move, 0))
	elif not queued.is_empty():
		d = queued.pop_front()
	game.step(d)
	if not game.alive:
		best[mode] = maxi(best[mode], game.score)
		print("oyun bitti: mod=%s skor=%d en_iyi=%d" % ["yz" if mode == Mode.AI else "insan", game.score, best[mode]])
		if mode == Mode.AI:
			status.text = "Skor %d. Yeni oyun başlıyor..." % game.score
		else:
			status.text = "Oyun bitti: %d. Tekrar için dokun ya da bir tuşa bas." % game.score
	_update_info()
	queue_redraw()


## Ağı şimdiki durumda çalıştırır, çizimi günceller ve seçtiği hamleyi döner (ağ yoksa -1).
func _think() -> int:
	if not _brain_ok():
		net.clear()
		return -1
	var values: Array = brain.forward(game.observe())
	var move := Brain.best(values.back())
	net.show_state(brain.layers, values, move)
	return move


func _start(m: Mode) -> void:
	mode = m
	game.starve_limit = Snake.W * Snake.H if mode == Mode.AI else 0
	game.reset()
	if mode == Mode.AI:
		games_played += 1
	queued.clear()
	tick = 0.0
	over_time = 0.0
	waiting = mode == Mode.HUMAN
	btn_speed.visible = mode == Mode.AI
	if mode == Mode.AI:
		status.text = _brain_status()
	else:
		status.text = "Başlamak için yön seç: oklar, WASD ya da parmağını kaydır"
	_think()
	_update_info()
	queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if mode != Mode.HUMAN:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		if not game.alive:
			_start(Mode.HUMAN)
			return
		var d := _key_dir(event.keycode)
		if d != Vector2i.ZERO:
			_queue(d)
	elif event is InputEventScreenTouch:
		if event.pressed:
			touch_start = event.position
			swiped = false
		elif not game.alive and not swiped:
			_start(Mode.HUMAN)
	elif event is InputEventScreenDrag and game.alive:
		var delta: Vector2 = event.position - touch_start
		if delta.length() > 40.0:
			if absf(delta.x) > absf(delta.y):
				_queue(Vector2i(1 if delta.x > 0 else -1, 0))
			else:
				_queue(Vector2i(0, 1 if delta.y > 0 else -1))
			touch_start = event.position
			swiped = true


func _queue(d: Vector2i) -> void:
	var last: Vector2i = queued.back() if not queued.is_empty() else game.dir
	if d != last and d != -last and queued.size() < 3:
		queued.append(d)
		if waiting:
			waiting = false
			status.text = "Sen oynuyorsun. Halka, yapay zekânın senin yerinde ne yapacağını gösterir."


func _key_dir(k: Key) -> Vector2i:
	match k:
		KEY_UP, KEY_W:
			return Vector2i.UP
		KEY_DOWN, KEY_S:
			return Vector2i.DOWN
		KEY_LEFT, KEY_A:
			return Vector2i.LEFT
		KEY_RIGHT, KEY_D:
			return Vector2i.RIGHT
	return Vector2i.ZERO


func _toggle_speed() -> void:
	speed = {1: 3, 3: 10, 10: 1}[speed]
	btn_speed.text = "Hız %dx" % speed


func _update_info() -> void:
	info[0].text = "Oyun %d" % games_played if mode == Mode.AI else "Sen"
	info[1].text = "Skor %d" % game.score
	if mode == Mode.AI:
		info[2].text = "Kalan hamle %d" % maxi(game.starve_limit - game.steps_since_food, 0)
	else:
		info[2].text = "En iyi %d" % best[Mode.HUMAN]


func _draw() -> void:
	var c := board_rect.size.x / Snake.W
	draw_rect(board_rect, BOARD)
	for i in Snake.W + 1:
		var o := board_rect.position
		draw_line(o + Vector2(i * c, 0), o + Vector2(i * c, board_rect.size.y), GRID, -1.0)  # -1: her ölçekte tek piksel
		draw_line(o + Vector2(0, i * c), o + Vector2(board_rect.size.x, i * c), GRID, -1.0)
	draw_rect(Rect2(board_rect.position + Vector2(game.food) * c, Vector2(c, c)).grow(-2), FOOD)
	for i in range(game.body.size() - 1, -1, -1):
		var r := Rect2(board_rect.position + Vector2(game.body[i]) * c, Vector2(c, c)).grow(-2)
		draw_rect(r, HEAD if i == 0 else SNAKE)
	if not game.alive:
		draw_rect(board_rect, Color(0, 0, 0, 0.55))
	# renk skalası: düşük (mavi) -> yüksek (kırmızı)
	var steps := 60
	for i in steps:
		var x := legend_rect.position.x + legend_rect.size.x * i / steps
		draw_rect(Rect2(x, legend_rect.position.y, legend_rect.size.x / steps + 1, legend_rect.size.y),
				NetView.shade_color(float(i) / (steps - 1)))
	var font := ThemeDB.fallback_font
	var y := legend_rect.end.y + 30
	draw_string(font, Vector2(legend_rect.position.x, y), "Düşük", HORIZONTAL_ALIGNMENT_LEFT, -1, 20, TEXT)
	draw_string(font, Vector2(legend_rect.end.x - 120, y), "Yüksek", HORIZONTAL_ALIGNMENT_RIGHT, 120, 20, TEXT)


func _build_ui() -> void:
	RenderingServer.set_default_clear_color(BG)
	ui = CanvasLayer.new()
	add_child(ui)
	for i in 3:
		info.append(_label(ui, 27, TEXT))
	status = _label(ui, 19, MUTED)
	status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	btn_ai = _button(ui, "Yapay zekâ", func(): _start(Mode.AI))
	btn_human = _button(ui, "Ben oynayayım", func(): _start(Mode.HUMAN))
	btn_speed = _button(ui, "Hız 1x", _toggle_speed)


func _label(parent: Node, font_size: int, color: Color) -> Label:
	var l := Label.new()
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", color)
	parent.add_child(l)
	return l


func _button(parent: Node, text: String, on_press: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE  # oklar butonlara değil yılana gitsin
	b.add_theme_font_size_override("font_size", 26)
	for state in ["normal", "hover", "pressed"]:
		var box := StyleBoxFlat.new()
		box.bg_color = BUTTON_HOVER if state != "normal" else BUTTON
		box.set_corner_radius_all(14)
		b.add_theme_stylebox_override(state, box)
	for state in ["font_color", "font_hover_color", "font_pressed_color"]:
		b.add_theme_color_override(state, TEXT)
	b.pressed.connect(on_press)
	parent.add_child(b)
	return b


func _layout() -> void:
	# Pencere genişse tahta solda, ağ sağda (1280x720 tasarım); dikse ağ altta (720x1280 tasarım).
	# Tasarım pencereye sığacak kadar küçültülüp ortalanır; Godot'nun ölçek ayarı hiç değişmez,
	# böylece pencere sonradan büyüyüp küçülse de görüntü bozulmaz.
	var vp := get_viewport_rect().size
	var landscape := vp.x > vp.y * 1.1
	var design := Vector2(1280, 720) if landscape else Vector2(720, 1280)
	var k := minf(vp.x / design.x, vp.y / design.y)
	position = (vp - design * k) * 0.5
	scale = Vector2(k, k)
	ui.offset = position
	ui.scale = scale
	var buttons: Array[Button] = [btn_ai, btn_human, btn_speed]
	if landscape:
		_place_info(Vector2(20, 18), 620.0, 24)
		board_rect = Rect2(50, 74, 560, 560)
		_place(status, Rect2(20, 646, 620, 30), 17)
		net.rect = Rect2(660, 30, 600, 500)
		legend_rect = Rect2(720, 548, 480, 12)
		for i in 3:
			_place(buttons[i], Rect2(670 + i * 197, 622, 183, 70), 22)
	else:
		_place_info(Vector2(0, 22), 720.0, 27)
		board_rect = Rect2(90, 82, 540, 540)
		_place(status, Rect2(20, 630, 680, 30), 19)
		net.rect = Rect2(10, 680, 700, 390)
		legend_rect = Rect2(90, 1086, 540, 14)
		for i in 3:
			_place(buttons[i], Rect2(20 + i * 233, 1164, 214, 80), 26)
	net.queue_redraw()
	queue_redraw()


func _place_info(origin: Vector2, width: float, font_size: int) -> void:
	for i in 3:
		_place(info[i], Rect2(origin + Vector2(i * width / 3.0, 0), Vector2(width / 3.0, 44)), font_size)


func _place(c: Control, r: Rect2, font_size: int) -> void:
	c.position = r.position
	c.size = r.size
	c.add_theme_font_size_override("font_size", font_size)


## Önce oyunun içindeki hazır ağı yükler. Web'de sayfanın yanındaki brain.json'ı da dener:
## Colab'da eğittiğin ağ oraya yazılır, sayfa yenilenince oyun onu kullanır.
func _load_brain() -> void:
	var f := FileAccess.open("res://brain.json", FileAccess.READ)
	if f and brain.load_json(f.get_as_text()):
		print("ağ yüklendi: ", brain.name)
	if OS.has_feature("web"):
		var http := HTTPRequest.new()
		add_child(http)
		http.request_completed.connect(_on_brain_fetched)
		var base = JavaScriptBridge.eval("window.location.href.split(/[?#]/)[0].replace(/[^\\/]*$/, '')")
		http.request("%sbrain.json?t=%d" % [base, int(Time.get_unix_time_from_system())])


func _on_brain_fetched(result: int, code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	if result == HTTPRequest.RESULT_SUCCESS and code == 200 and brain.load_json(body.get_string_from_utf8()):
		print("ağ yüklendi (web): ", brain.name)
		if mode == Mode.AI and game.alive:
			status.text = _brain_status()
		_think()


## Ağ var mı ve bu oyunun gözlem sayısına uyuyor mu? (Kurallar değişip gözlem sayısı değişirse eski ağ uymaz.)
func _brain_ok() -> bool:
	return not brain.layers.is_empty() and brain.inputs == Snake.OBS_SIZE


func _brain_status() -> String:
	if brain.layers.is_empty():
		return "Yapay zekâ: ağ yüklenemedi"
	if not _brain_ok():
		return "Yapay zekâ: bu ağ %d sayı görüyor, oyun %d veriyor. Önce yeniden eğit." % [brain.inputs, Snake.OBS_SIZE]
	return "Yapay zekâ: " + brain.name
