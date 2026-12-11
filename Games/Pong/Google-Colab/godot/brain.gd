extends RefCounted
## Colab'da eğitilen küçük sinir ağı. brain.json'daki ağırlıklarla oyunun içinde çalışır;
## Python ya da ek kütüphane gerekmez, bu yüzden web'de ve telefonda da çalışır.

var layers: Array = []  # her katman: {"w": satır başına PackedFloat32Array, "b": PackedFloat32Array, "act": "tanh" | "relu" | "none"}
var name := ""
var inputs := 0  # ağın beklediği gözlem sayısı


## brain.json: {"name": ..., "layers": [{"shape": [çıkış, giriş], "w": base64 float32, "b": base64 float32, "act": ...}]}
func load_json(text: String) -> bool:
	var data = JSON.parse_string(text)
	if typeof(data) != TYPE_DICTIONARY or not data.has("layers"):
		return false
	var parsed: Array = []
	for l in data["layers"]:
		var n_out := int(l["shape"][0])
		var n_in := int(l["shape"][1])
		var w := Marshalls.base64_to_raw(l["w"]).to_float32_array()
		var rows: Array[PackedFloat32Array] = []
		for j in n_out:
			rows.append(w.slice(j * n_in, (j + 1) * n_in))
		parsed.append({"w": rows, "b": Marshalls.base64_to_raw(l["b"]).to_float32_array(), "act": l["act"]})
	layers = parsed
	name = data.get("name", "")
	inputs = int(data["layers"][0]["shape"][1])
	return true


## Ağı çalıştırır ve her katmanın değerlerini döner: [girdi, gizli katmanlar..., çıktı puanları].
## Ekrandaki ağ çizimi bu değerlerle renklenir.
func forward(obs: PackedFloat32Array) -> Array:
	var values := [obs]
	var x := obs
	for l in layers:
		var b: PackedFloat32Array = l["b"]
		var y := PackedFloat32Array()
		y.resize(b.size())
		for j in b.size():
			var row: PackedFloat32Array = l["w"][j]
			var s := b[j]
			for i in x.size():
				s += row[i] * x[i]
			if l["act"] == "tanh":
				s = tanh(s)
			elif l["act"] == "relu":
				s = maxf(s, 0.0)
			y[j] = s
		values.append(y)
		x = y
	return values


## En yüksek puanlı çıkışın sırası (0 düz, 1 sağ, 2 sol).
static func best(scores: PackedFloat32Array) -> int:
	var b := 0
	for j in scores.size():
		if scores[j] > scores[b]:
			b = j
	return b
