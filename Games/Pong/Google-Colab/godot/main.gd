extends Node2D
## Ekrandaki Pong: sağdaki raketi yapay zekâ (brain.json) oynar, soldakini bot ya da sen. Geniş pencerede oyun solda,
## yapay zekânın beyni sağında; dik pencerede beyin altta canlı çizilir. Oyun "-- --train" ile açılırsa eğitim köprüsünü (trainer.gd) çalıştırır.

const Pong = preload("res://pong_game.gd")
const Brain = preload("res://brain.gd")
const NetView = preload("res://net_view.gd")

const BG := Color("#0b0b0e")
const SAHA := Color("#000000")
const CIZGI := Color("#33333a")
const TOP_RENK := Color("#f2f2f5")
const YZ_RENK := Color("#5b8cff")  # yapay zekânın raketi
const RAKIP_RENK := Color("#d9d9df")
const TEXT := Color("#f2f2f5")
const MUTED := Color("#8e8e98")
const BUTTON := Color("#1d1d23")
const BUTTON_HOVER := Color("#2a2a33")
const STEPS_PER_SEC := 50.0

enum Mode { AI, HUMAN }

var game = Pong.new()
var brain = Brain.new()
var net = NetView.new()
var mode := Mode.AI
var speed := 1  # yapay zekâ modunda hız çarpanı
var tick := 0.0
var pause := 0.0  # sayıdan sonra kısa bekleme
var points := [0, 0]  # bu oturumda yapay zekânın [kaybettiği, kazandığı] sayılar
var touch_y := -1.0  # insan modunda parmak ya da fareyle raket hedefi (saha birimi)
var key_up := false
var key_down := false
var saha_rect := Rect2()
var legend_rect := Rect2()

var ui: CanvasLayer
var info: Array[Label] = []  # rakip skoru, kazanma oranı, yapay zekâ skoru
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
	net.input_names = Pong.OBS_NAMES
	net.output_names = Pong.ACTION_NAMES
	add_child(net)
	_build_ui()
	_load_brain()
	get_viewport().size_changed.connect(_layout)
	_layout()
	_start(Mode.AI)


func _process(delta: float) -> void:
	if pause > 0:
		pause -= delta
		if pause <= 0:
			game.yeni_top()
			_think()
		queue_redraw()
		return
	tick += delta
	var period := 1.0 / (STEPS_PER_SEC * (speed if mode == Mode.AI else 1))
	while tick >= period and pause <= 0:
		tick -= period
		_advance()
	queue_redraw()


func _advance() -> void:
	var ai_move := _think()  # yapay zekânın seçimi (ağ yoksa durur)
	game.step(ai_move if ai_move >= 0 else 1, _human_move() if mode == Mode.HUMAN else -1)
	if game.kacirdi or game.kazandi:
		points[1 if game.kazandi else 0] += 1
		print("sayı: %s  skor %d-%d" % ["yz" if game.kazandi else "rakip", game.skor[0], game.skor[1]])
		pause = 0.7
	_update_info()


## Ağı şimdiki durumda çalıştırır, çizimi günceller ve seçtiği hamleyi döner (ağ yoksa -1).
func _think() -> int:
	if not _brain_ok():
		net.clear()
		return -1
	var values: Array = brain.forward(game.observe())
	var move := Brain.best(values.back())
	net.show_state(brain.layers, values, move)
	return move


func _human_move() -> int:
	if touch_y >= 0:
		var fark: float = touch_y - game.sol
		return 1 if absf(fark) < 4 else (2 if fark > 0 else 0)
	if key_up != key_down:
		return 0 if key_up else 2
	return 1


func _start(m: Mode) -> void:
	mode = m
	game.skor = [0, 0]
	game.sol = Pong.BOY / 2
	game.sag = Pong.BOY / 2
	game.yeni_top()
	points = [0, 0]
	tick = 0.0
	pause = 0.4
	touch_y = -1.0
	btn_speed.visible = mode == Mode.AI
	if mode == Mode.AI:
		status.text = _brain_status()
	else:
		status.text = "Sen soldasın: oklar, W / S ya da parmağınla sürükle"
	_think()
	_update_info()
	queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if mode != Mode.HUMAN:
		return
	if event is InputEventKey:
		if event.keycode in [KEY_UP, KEY_W]:
			key_up = event.pressed
		elif event.keycode in [KEY_DOWN, KEY_S]:
			key_down = event.pressed
		touch_y = -1.0
	elif event is InputEventScreenTouch:
		touch_y = _court_y(event.position) if event.pressed else -1.0
	elif event is InputEventScreenDrag:
		touch_y = _court_y(event.position)


func _court_y(screen_pos: Vector2) -> float:
	var p := (screen_pos - position) / scale  # tasarım koordinatı
	return clampf((p.y - saha_rect.position.y) / saha_rect.size.y * Pong.BOY, 0, Pong.BOY)


func _toggle_speed() -> void:
	speed = {1: 3, 3: 10, 10: 1}[speed]
	btn_speed.text = "Hız %dx" % speed


func _update_info() -> void:
	var toplam: int = points[0] + points[1]
	info[0].text = ("Sen %d" if mode == Mode.HUMAN else "Rakip %d") % game.skor[0]
	info[1].text = "Kazanma %%%d" % roundi(100.0 * points[1] / toplam) if toplam > 0 else "Kazanma -"
	info[2].text = "Yapay zekâ %d" % game.skor[1]


func _draw() -> void:
	var k := saha_rect.size.x / Pong.EN
	var o := saha_rect.position
	draw_rect(saha_rect, SAHA)
	for i in range(0, int(Pong.BOY), 20):  # orta çizgi
		draw_rect(Rect2(o + Vector2(Pong.EN / 2 - 1.5, i + 5) * k, Vector2(3, 10) * k), CIZGI)
	draw_rect(saha_rect, CIZGI, false, 2.0)
	var font := ThemeDB.fallback_font
	for i in 2:  # büyük skorlar
		draw_string(font, o + Vector2(Pong.EN * (0.25 + 0.5 * i) * k - 60, 90), str(game.skor[i]), HORIZONTAL_ALIGNMENT_CENTER, 120, 72, Color(1, 1, 1, 0.22))
	draw_rect(Rect2(o + Vector2(Pong.SOL_X - 8, game.sol - Pong.RAKET / 2) * k, Vector2(8, Pong.RAKET) * k), RAKIP_RENK)
	draw_rect(Rect2(o + Vector2(Pong.SAG_X, game.sag - Pong.RAKET / 2) * k, Vector2(8, Pong.RAKET) * k), YZ_RENK)
	if pause <= 0 and game.x > 0 and game.x < Pong.EN:
		draw_rect(Rect2(o + Vector2(game.x - Pong.TOP / 2, game.y - Pong.TOP / 2) * k, Vector2(Pong.TOP, Pong.TOP) * k), TOP_RENK)
	var steps := 60  # renk skalası: düşük (mavi) -> yüksek (kırmızı)
	for i in steps:
		var x := legend_rect.position.x + legend_rect.size.x * i / steps
		draw_rect(Rect2(x, legend_rect.position.y, legend_rect.size.x / steps + 1, legend_rect.size.y), NetView.shade_color(float(i) / (steps - 1)))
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
	b.focus_mode = Control.FOCUS_NONE  # oklar butonlara değil rakete gitsin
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
	# Pencere genişse saha solda, ağ sağda (1280x720 tasarım); dikse ağ altta (720x1280 tasarım).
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
		_place_info(Vector2(20, 58), 640.0, 26)
		saha_rect = Rect2(20, 114, 640, 480)
		_place(status, Rect2(20, 606, 640, 30), 18)
		net.rect = Rect2(690, 30, 570, 500)
		legend_rect = Rect2(745, 548, 460, 12)
		for i in 3:
			_place(buttons[i], Rect2(694 + i * 190, 622, 176, 70), 22)
	else:
		_place_info(Vector2(0, 22), 720.0, 27)
		saha_rect = Rect2(20, 80, 680, 510)
		_place(status, Rect2(20, 600, 680, 30), 19)
		net.rect = Rect2(10, 650, 700, 400)
		legend_rect = Rect2(90, 1070, 540, 14)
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
		if mode == Mode.AI:
			status.text = _brain_status()
		_think()


## Ağ var mı ve bu oyunun gözlem sayısına uyuyor mu? (Kurallar değişip gözlem sayısı değişirse eski ağ uymaz.)
func _brain_ok() -> bool:
	return not brain.layers.is_empty() and brain.inputs == Pong.OBS_SIZE


func _brain_status() -> String:
	if brain.layers.is_empty():
		return "Yapay zekâ: ağ yüklenemedi"
	if not _brain_ok():
		return "Yapay zekâ: bu ağ %d sayı görüyor, oyun %d veriyor. Önce yeniden eğit." % [brain.inputs, Pong.OBS_SIZE]
	return "Yapay zekâ: " + brain.name
