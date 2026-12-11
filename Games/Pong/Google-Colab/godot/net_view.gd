extends Node2D
## Yapay zekânın beynini canlı çizer. Düğümün rengi o anki değeri (mavi düşük, kırmızı yüksek),
## çizginin parlaklığı o bağlantıdan geçen sinyalin gücü (ağırlık x önceki düğümün değeri).
## Çıktıda beyaz halka, yapay zekânın seçtiği hamle.

const Brain = preload("res://brain.gd")

const LOW := Color("#3b4bd6")
const MID := Color("#8a43b0")
const HIGH := Color("#e2503c")
const TEXT := Color("#e9e9ee")
const LABEL_LEFT := 165.0  # girdi adları için soldaki boşluk
const LABEL_RIGHT := 80.0  # çıktı adları için sağdaki boşluk

var rect := Rect2()  # ağın çizileceği alan
var input_names: PackedStringArray = []
var output_names: PackedStringArray = []
var _layers: Array = []  # ağırlıklar (brain.layers)
var _raw: Array = []  # her katmanın ham değerleri
var _shade: Array = []  # her katmanın 0..1 arası renk değeri
var _chosen := -1


## Mavi -> mor -> kırmızı renk skalası (t: 0..1).
static func shade_color(t: float) -> Color:
	t = clampf(t, 0.0, 1.0)
	return LOW.lerp(MID, t * 2.0) if t < 0.5 else MID.lerp(HIGH, t * 2.0 - 1.0)


## Yeni durum: brain.forward()'un döndürdüğü değerler ve seçilen hamle.
func show_state(layers: Array, values: Array, chosen: int) -> void:
	_layers = layers
	_raw = values
	_chosen = chosen
	_shade = []
	for l in values.size():
		var v: PackedFloat32Array = values[l]
		var s := PackedFloat32Array()
		s.resize(v.size())
		if l == values.size() - 1:  # çıktı puanları -> olasılık (softmax)
			var m := v[Brain.best(v)]
			var total := 0.0
			for j in v.size():
				s[j] = exp(v[j] - m)
				total += s[j]
			for j in v.size():
				s[j] /= total
		elif l == 0:  # girdiler zaten 0 ya da 1
			s = v.duplicate()
		else:  # tanh: -1..1 -> 0..1
			for j in v.size():
				s[j] = (v[j] + 1.0) * 0.5
		_shade.append(s)
	queue_redraw()


func clear() -> void:
	_shade = []
	queue_redraw()


func _draw() -> void:
	if _shade.is_empty():
		return
	var n := _shade.size()
	var pos: Array = []  # her katmandaki düğümlerin yerleri
	var radius: Array = []
	for l in n:
		var count: int = _shade[l].size()
		var gap := minf(rect.size.y / count, 44.0)
		var x := lerpf(rect.position.x + LABEL_LEFT, rect.end.x - LABEL_RIGHT, float(l) / (n - 1))
		var top := rect.position.y + (rect.size.y - gap * count) * 0.5 + gap * 0.5
		var p: Array[Vector2] = []
		for i in count:
			p.append(Vector2(x, top + i * gap))
		pos.append(p)
		radius.append(clampf(gap * 0.32, 4.0, 11.0))

	for l in n - 1:  # bağlantılar: güçlü sinyal parlak, zayıf sinyal sönük
		var src: PackedFloat32Array = _raw[l]
		for j in _shade[l + 1].size():
			var row: PackedFloat32Array = _layers[l]["w"][j]
			for i in src.size():
				var a := clampf(0.06 + absf(row[i] * src[i]) * 0.45, 0.06, 0.8)
				draw_line(pos[l][i], pos[l + 1][j], Color(1, 1, 1, a), 1.0, true)

	for l in n:  # düğümler
		for i in _shade[l].size():
			draw_circle(pos[l][i], radius[l] + 1.5, Color.BLACK)
			draw_circle(pos[l][i], radius[l], shade_color(_shade[l][i]))
	if _chosen >= 0:
		draw_arc(pos[n - 1][_chosen], radius[n - 1] + 5.0, 0.0, TAU, 40, Color.WHITE, 2.5, true)

	var font := ThemeDB.fallback_font
	for i in mini(input_names.size(), pos[0].size()):
		draw_string(font, Vector2(rect.position.x, pos[0][i].y + 7), input_names[i], HORIZONTAL_ALIGNMENT_RIGHT,
				LABEL_LEFT - 20.0, 19, TEXT)
	for i in mini(output_names.size(), pos[n - 1].size()):
		draw_string(font, Vector2(pos[n - 1][i].x + 20.0, pos[n - 1][i].y + 8), output_names[i], HORIZONTAL_ALIGNMENT_LEFT,
				-1, 22, TEXT)

