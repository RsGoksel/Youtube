extends RefCounted
## Pong oyununun kuralları. Çizim yok: hem ekrandaki oyun hem eğitim köprüsü (trainer.gd) bunu kullanır,
## böylece yapay zekâ tam olarak ekrandaki oyunla eğitilir. Yapay zekâ sağdaki raketi oynar.

const EN := 400.0  # saha
const BOY := 300.0
const RAKET := 60.0  # raketin boyu
const SOL_X := 24.0  # raketlerin topa bakan yüzü
const SAG_X := 376.0
const TOP := 8.0  # topun kenarı
const HIZ_ILK := 6.0  # topun ilk ve en yüksek hızı (adım başına)
const HIZ_MAX := 11.0
const HIZ_RAKET := 7.0  # raketlerin adım başına en yüksek hızı
const HIZ_BOT := 4.5
const OBS_SIZE := 7
const N_ACTIONS := 3  # 0 yukarı, 1 dur, 2 aşağı
# Ekrandaki ağ çiziminde girdi ve çıktıların adları (observe() ile aynı sırada)
const OBS_NAMES: PackedStringArray = ["top x", "top y", "top hız x", "top hız y", "raketim", "rakip", "top - raket"]
const ACTION_NAMES: PackedStringArray = ["yukarı", "dur", "aşağı"]
# Eğitimde her adımın olayları; ödülü yapay zekâ tarafı (Python) bunlardan hesaplar
const EVENT_NAMES: PackedStringArray = ["vurdu", "kacirdi", "kazandi", "yaklasti"]

var x := 0.0  # top
var y := 0.0
var vx := 0.0
var vy := 0.0
var sol := BOY / 2  # raketlerin orta noktası
var sag := BOY / 2
var skor := [0, 0]  # [rakip, yapay zekâ]
var vurdu := false  # son adımda yapay zekâ topa vurdu mu
var kacirdi := false  # yapay zekâ sayı kaybetti mi
var kazandi := false  # yapay zekâ sayı kazandı mı
var yaklasti := 0  # top gelirken raket topun hizasına yaklaştı: 1, uzaklaştı: -1
var rng := RandomNumberGenerator.new()


## Top ortadan, rastgele bir yöne ve açıyla atılır.
func yeni_top() -> void:
	var aci := rng.randf_range(-0.5, 0.5)
	var yon := -1.0 if rng.randi() % 2 == 0 else 1.0
	x = EN / 2
	y = BOY / 2 + rng.randf_range(-80, 80)
	vx = yon * HIZ_ILK * cos(aci)
	vy = HIZ_ILK * sin(aci)


## Bir adım. hamle: sağ raket (0 yukarı, 1 dur, 2 aşağı). sol_hamle -1 ise sol raketi bot oynar.
func step(hamle: int, sol_hamle: int = -1) -> void:
	vurdu = false
	kacirdi = false
	kazandi = false
	var once_fark := absf(y - sag)
	sag = _kaydir(sag, [-HIZ_RAKET, 0.0, HIZ_RAKET][hamle])
	var fark := absf(y - sag)
	yaklasti = 0 if vx < 0 or fark == once_fark else (1 if fark < once_fark else -1)
	sol = _kaydir(sol, _bot() if sol_hamle < 0 else [-HIZ_RAKET, 0.0, HIZ_RAKET][sol_hamle])
	var r := TOP / 2
	var once := x
	x += vx
	y += vy
	if y < r or y > BOY - r:  # üst ve alt duvar
		y = 2 * r - y if y < r else 2 * (BOY - r) - y
		vy = -vy
	if vx > 0 and once + r < SAG_X and SAG_X <= x + r and absf(y - sag) <= RAKET / 2 + r:
		x = SAG_X - r
		_sektir(sag, -1)
		vurdu = true
	elif vx < 0 and once - r > SOL_X and SOL_X >= x - r and absf(y - sol) <= RAKET / 2 + r:
		x = SOL_X + r
		_sektir(sol, 1)
	elif x > EN + r:
		kacirdi = true
		skor[0] += 1
	elif x < -r:
		kazandi = true
		skor[1] += 1


## Yapay zekânın gördüğü 7 sayı (OBS_NAMES sırasıyla), hepsi 0 ile 1 arasında.
func observe() -> PackedFloat32Array:
	return PackedFloat32Array([x / EN, y / BOY, vx / HIZ_MAX / 2 + 0.5, vy / HIZ_MAX / 2 + 0.5,
			sag / BOY, sol / BOY, (y - sag) / BOY / 2 + 0.5])


## Bu adımın olayları (EVENT_NAMES sırasıyla).
func events() -> PackedFloat32Array:
	return PackedFloat32Array([float(vurdu), float(kacirdi), float(kazandi), float(yaklasti)])


func _kaydir(raket: float, hiz: float) -> float:
	return clampf(raket + hiz, RAKET / 2, BOY - RAKET / 2)


## Basit rakip: top kendine gelirken topu, giderken ortayı izler; yapay zekâdan yavaştır.
func _bot() -> float:
	var hedef := y if vx < 0 else BOY / 2
	var fark := hedef - sol
	return 0.0 if absf(fark) < 4 else clampf(fark, -HIZ_BOT, HIZ_BOT)


## Top raketin neresine çarptıysa o açıyla döner: ortası düz, kenarları dik.
func _sektir(raket: float, yon: float) -> void:
	var yer := clampf((y - raket) / (RAKET / 2 + TOP / 2), -1.0, 1.0)
	var hiz := minf(HIZ_MAX, Vector2(vx, vy).length() * 1.05)
	var aci := yer * 0.9
	vx = yon * hiz * cos(aci)
	vy = hiz * sin(aci)
