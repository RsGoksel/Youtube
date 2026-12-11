extends Node2D
## Ekrandaki oyun: yılanı yapay zekâ (brain.json) ya da sen oynarsın.
## Oyun "-- --train" ile açılırsa ekran yerine eğitim köprüsünü (trainer.gd) çalıştırır.

const Snake = preload("res://snake_game.gd")
const Brain = preload("res://brain.gd")

const BG := Color("#f7f6f3")
const BOARD := Color("#ffffff")
const GRID := Color("#ebe9e4")
const SNAKE := Color("#40a85a")
const HEAD := Color("#1f6f35")
const FOOD := Color("#e03131")
const TEXT := Color("#37352f")

enum Mode { AI, HUMAN }

var game = Snake.new()
var brain = Brain.new()
var mode := Mode.AI
var speed := 1  # yapay zekâ hız çarpanı
var tick := 0.0
var over_time := 0.0
var waiting := false  # insan modunda ilk yön seçilene kadar yılan durur
var best := {Mode.AI: 0, Mode.HUMAN: 0}
var queued: Array[Vector2i] = []  # insanın sıradaki dönüşleri
var touch_start := Vector2.ZERO
var swiped := false
var board_rect := Rect2()

var title: Label
var info: Label
var status: Label
var btn_ai: Button
var btn_human: Button
var btn_speed: Button


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if "--train" in args:
		set_process(false)
		preload("res://trainer.gd").new().run(args)
		get_tree().quit()
		return
	game.rng.randomize()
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
	var d: Vector2i = game.dir
	if mode == Mode.AI:
		d = game.turn(brain.act(game.observe()) if _brain_ok() else 0)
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


func _start(m: Mode) -> void:
	mode = m
	game.starve_limit = Snake.W * Snake.H if mode == Mode.AI else 0
	game.reset()
	queued.clear()
	tick = 0.0
	over_time = 0.0
	waiting = mode == Mode.HUMAN
	btn_speed.visible = mode == Mode.AI
	if mode == Mode.AI:
		status.text = _brain_status()
	else:
		status.text = "Başlamak için yön seç: oklar, WASD ya da parmağını kaydır"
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
			status.text = ""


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
	btn_speed.text = "Hız: %dx" % speed


func _update_info() -> void:
	var who := "Yapay zekâ" if mode == Mode.AI else "Sen"
	info.text = "%s  ·  Skor %d  ·  En iyi %d" % [who, game.score, best[mode]]


func _draw() -> void:
	var c := board_rect.size.x / Snake.W
	draw_rect(board_rect.grow(6), GRID)
	draw_rect(board_rect, BOARD)
	for i in range(1, Snake.W):
		var o := board_rect.position
		draw_line(o + Vector2(i * c, 0), o + Vector2(i * c, board_rect.size.y), GRID, 1.0)
		draw_line(o + Vector2(0, i * c), o + Vector2(board_rect.size.x, i * c), GRID, 1.0)
	draw_circle(board_rect.position + (Vector2(game.food) + Vector2(0.5, 0.5)) * c, c * 0.36, FOOD)
	for i in range(game.body.size() - 1, -1, -1):
		var r := Rect2(board_rect.position + Vector2(game.body[i]) * c, Vector2(c, c)).grow(-2)
		draw_rect(r, HEAD if i == 0 else SNAKE)
	if not game.alive:
		draw_rect(board_rect, Color(1, 1, 1, 0.55))


func _build_ui() -> void:
	RenderingServer.set_default_clear_color(BG)
	var ui := CanvasLayer.new()
	add_child(ui)
	title = _label(ui, 56)
	title.text = "YILAN"
	info = _label(ui, 30)
	status = _label(ui, 24)
	status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	btn_ai = _button(ui, "Yapay zekâ oynasın", func(): _start(Mode.AI))
	btn_human = _button(ui, "Ben oynayayım", func(): _start(Mode.HUMAN))
	btn_speed = _button(ui, "Hız: 1x", _toggle_speed)


func _label(parent: Node, font_size: int) -> Label:
	var l := Label.new()
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", TEXT)
	parent.add_child(l)
	return l


func _button(parent: Node, text: String, on_press: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE  # oklar butonlara değil yılana gitsin
	b.add_theme_font_size_override("font_size", 30)
	b.pressed.connect(on_press)
	parent.add_child(b)
	return b


func _layout() -> void:
	var vp := get_viewport_rect().size
	var cell := floorf(minf(vp.x - 40.0, vp.y - 520.0) / Snake.W)
	var side := cell * Snake.W
	board_rect = Rect2((vp.x - side) / 2.0, 170.0, side, side)
	title.position = Vector2(0, 28)
	title.size = Vector2(vp.x, 70)
	info.position = Vector2(0, 108)
	info.size = Vector2(vp.x, 44)
	var y := board_rect.end.y + 18.0
	status.position = Vector2(20, y)
	status.size = Vector2(vp.x - 40, 40)
	var bw := minf(vp.x - 40.0, 640.0)
	var x := (vp.x - bw) / 2.0
	for i in 3:
		var b: Button = [btn_ai, btn_human, btn_speed][i]
		b.position = Vector2(x, y + 70.0 + i * 92.0)
		b.size = Vector2(bw, 80)
	queue_redraw()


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


## Ağ var mı ve bu oyunun gözlem sayısına uyuyor mu? (Kurallar değişip gözlem sayısı değişirse eski ağ uymaz.)
func _brain_ok() -> bool:
	return not brain.layers.is_empty() and brain.inputs == Snake.OBS_SIZE


func _brain_status() -> String:
	if brain.layers.is_empty():
		return "Yapay zekâ: ağ yüklenemedi"
	if not _brain_ok():
		return "Yapay zekâ: bu ağ %d sayı görüyor, oyun %d veriyor. Önce yeniden eğit." % [brain.inputs, Snake.OBS_SIZE]
	return "Yapay zekâ: " + brain.name
