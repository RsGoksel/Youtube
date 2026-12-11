extends RefCounted
## Eğitim köprüsü. Oyun ekransız (--headless) açılır ve Python'a (yz/ortam.py) TCP ile bağlanır.
## Tek Godot süreci N oyunu aynı anda oynatır: Python her adımda N hamle yollar, N gözlem ve olay alır.
## Ödülü Python bu olaylardan hesaplar.
##
## Mesajlar (little-endian):
##   Godot -> Python, bağlanınca:  int32 N, int32 gözlem boyu, int32 hamle sayısı
##   Python -> Godot:  0 = hepsini baştan başlat | 1 + N bayt hamle = bir adım | 2 = kapat
##   Godot -> Python:  N x gözlem float32 (sıfırlama ve adımdan sonra)
##                     adımdan sonra ayrıca: N bayt yem yedi mi, N bayt öldü mü, N int8 yeme yaklaştı mı (1 / -1 / 0),
##                     N int32 biten oyunun skoru

const Snake = preload("res://snake_game.gd")


func run(args: PackedStringArray) -> void:
	var port := 11008
	var n := 64
	var seed := 1
	for a in args:
		if a.begins_with("--port="):
			port = int(a.get_slice("=", 1))
		elif a.begins_with("--n="):
			n = int(a.get_slice("=", 1))
		elif a.begins_with("--seed="):
			seed = int(a.get_slice("=", 1))

	var tcp := StreamPeerTCP.new()
	if tcp.connect_to_host("127.0.0.1", port) != OK:
		push_error("eğitim sunucusuna bağlanılamadı: %d" % port)
		return
	while tcp.get_status() == StreamPeerTCP.STATUS_CONNECTING:
		tcp.poll()
		OS.delay_msec(5)
	if tcp.get_status() != StreamPeerTCP.STATUS_CONNECTED:
		push_error("eğitim sunucusuna bağlanılamadı: %d" % port)
		return
	tcp.set_no_delay(true)

	var games: Array = []
	for i in n:
		var g = Snake.new()
		g.rng.seed = seed * 100003 + i
		g.reset()
		games.append(g)

	var hello := StreamPeerBuffer.new()
	hello.put_32(n)
	hello.put_32(Snake.OBS_SIZE)
	hello.put_32(Snake.N_ACTIONS)
	tcp.put_data(hello.data_array)

	while true:
		var got := tcp.get_data(1)
		if got[0] != OK:
			break
		var cmd: int = got[1][0]
		if cmd == 0:
			for g in games:
				g.reset()
			tcp.put_data(_observe_all(games).to_byte_array())
		elif cmd == 1:
			got = tcp.get_data(n)
			if got[0] != OK:
				break
			var actions: PackedByteArray = got[1]
			var ate := PackedByteArray()
			var died := PackedByteArray()
			var closer := PackedByteArray()
			var scores := PackedInt32Array()
			ate.resize(n)
			died.resize(n)
			closer.resize(n)
			scores.resize(n)
			for i in n:
				var g = games[i]
				g.step(g.turn(actions[i]))
				ate[i] = 1 if g.ate else 0
				closer[i] = g.closer & 0xFF  # -1 -> 255; Python int8 olarak okur
				if not g.alive:
					died[i] = 1
					scores[i] = g.score
					g.reset()
			var out := _observe_all(games).to_byte_array()
			out.append_array(ate)
			out.append_array(died)
			out.append_array(closer)
			out.append_array(scores.to_byte_array())
			tcp.put_data(out)
		else:
			break
	tcp.disconnect_from_host()


func _observe_all(games: Array) -> PackedFloat32Array:
	var obs := PackedFloat32Array()
	for g in games:
		obs.append_array(g.observe())
	return obs
