extends RefCounted
## Yılan oyununun kuralları. Çizim yok: hem ekrandaki oyun hem eğitim köprüsü (trainer.gd) bunu kullanır,
## böylece yapay zekâ tam olarak ekrandaki oyunla eğitilir.

const W := 15
const H := 15
const DIRS: Array[Vector2i] = [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT]  # saat yönünde
const OBS_SIZE := 11
const N_ACTIONS := 3  # 0 düz git, 1 sağa dön, 2 sola dön
# Ekrandaki ağ çiziminde girdi ve çıktıların adları (observe() ve turn() ile aynı sırada)
const OBS_NAMES: PackedStringArray = ["önde engel", "sağda engel", "solda engel", "yön yukarı", "yön sağ", "yön aşağı",
		"yön sol", "yem yukarıda", "yem sağda", "yem aşağıda", "yem solda"]
const ACTION_NAMES: PackedStringArray = ["düz", "sağa", "sola"]

var body: Array[Vector2i] = []  # body[0] baş
var dir := Vector2i.RIGHT
var food := Vector2i.ZERO
var alive := true
var score := 0
var steps_since_food := 0
var starve_limit := W * H  # bu kadar adım yem yemezse oyun biter (0 = sınırsız)
var rng := RandomNumberGenerator.new()
var ate := false  # son adımda yem yedi mi
var closer := 0  # son adımda yeme yaklaştı mı: 1 yaklaştı, -1 uzaklaştı, 0 yedi ya da öldü


func reset() -> void:
	var c := Vector2i(W / 2, H / 2)
	body = [c, c + Vector2i.LEFT, c + 2 * Vector2i.LEFT]
	dir = Vector2i.RIGHT
	alive = true
	score = 0
	steps_since_food = 0
	_place_food()


## Duvar ya da gövde mi? Kuyruğun ucu bir sonraki adımda çekileceği için engel sayılmaz.
func blocked(p: Vector2i) -> bool:
	if p.x < 0 or p.y < 0 or p.x >= W or p.y >= H:
		return true
	var i := body.find(p)
	return i != -1 and i != body.size() - 1


## Göreli hamleyi (düz, sağ, sol) mutlak yöne çevirir.
func turn(action: int) -> Vector2i:
	var i := DIRS.find(dir)
	if action == 1:
		return DIRS[(i + 1) % 4]
	if action == 2:
		return DIRS[(i + 3) % 4]
	return dir


## Bir adım ilerler. Ödülü yapay zekâ tarafı (Python) bu adımın olaylarından hesaplar: ate, closer, alive.
func step(new_dir: Vector2i) -> void:
	ate = false
	closer = 0
	if not alive:
		return
	if new_dir != -dir:
		dir = new_dir
	var head := body[0] + dir
	steps_since_food += 1
	if blocked(head) or (starve_limit > 0 and steps_since_food > starve_limit):
		alive = false
		return
	var before := _dist(body[0])
	body.push_front(head)
	if head == food:
		ate = true
		score += 1
		steps_since_food = 0
		_place_food()
		return
	body.pop_back()
	closer = 1 if _dist(head) < before else -1


## Yapay zekânın gördüğü 11 sayı: önde/sağda/solda engel var mı, hangi yöne gidiyor, yem ne tarafta.
func observe() -> PackedFloat32Array:
	var h := body[0]
	var o := PackedFloat32Array()
	o.resize(OBS_SIZE)
	o[0] = float(blocked(h + turn(0)))
	o[1] = float(blocked(h + turn(1)))
	o[2] = float(blocked(h + turn(2)))
	o[3] = float(dir == Vector2i.UP)
	o[4] = float(dir == Vector2i.RIGHT)
	o[5] = float(dir == Vector2i.DOWN)
	o[6] = float(dir == Vector2i.LEFT)
	o[7] = float(food.y < h.y)
	o[8] = float(food.x > h.x)
	o[9] = float(food.y > h.y)
	o[10] = float(food.x < h.x)
	return o


func _dist(p: Vector2i) -> int:
	return absi(p.x - food.x) + absi(p.y - food.y)


func _place_food() -> void:
	var free: Array[Vector2i] = []
	for y in H:
		for x in W:
			var p := Vector2i(x, y)
			if not body.has(p):
				free.append(p)
	if free.is_empty():  # tahta doldu
		alive = false
		return
	food = free[rng.randi_range(0, free.size() - 1)]
