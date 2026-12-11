extends RefCounted
## Eğitim köprüsü. Oyun ekransız (--headless) açılır ve Python'a (yz/ortam.py) TCP ile bağlanır.
## Tek Godot süreci N maçı aynı anda oynatır: Python her adımda N hamle yollar, N gözlem ve olay alır.
## Ödülü Python bu olaylardan hesaplar. Her sayı bir bölümdür; biten sayıdan sonra top yeniden atılır.
##
## Mesajlar (little-endian):
##   Godot -> Python, bağlanınca:  int32 N, int32 gözlem boyu, int32 hamle sayısı, int32 olay sayısı E,
##                                 int32 uzunluk + olay adları (virgülle ayrılmış, UTF-8)
##   Python -> Godot:  0 = hepsini baştan başlat | 1 + N bayt hamle = bir adım | 2 = kapat
##   Godot -> Python:  N x gözlem float32 (sıfırlama ve adımdan sonra)
##                     adımdan sonra ayrıca: N x E olay float32, N bayt bitti mi, N int32 sonuç (1 kazandı, 0 kaybetti)

const Pong = preload("res://pong_game.gd")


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
		var g = Pong.new()
		g.rng.seed = seed * 100003 + i
		g.yeni_top()
		games.append(g)

	var hello := StreamPeerBuffer.new()
	hello.put_32(n)
	hello.put_32(Pong.OBS_SIZE)
	hello.put_32(Pong.N_ACTIONS)
	hello.put_32(Pong.EVENT_NAMES.size())
	var adlar := ",".join(Pong.EVENT_NAMES).to_utf8_buffer()
	hello.put_32(adlar.size())
	hello.put_data(adlar)
	tcp.put_data(hello.data_array)

	while true:
		var got := tcp.get_data(1)
		if got[0] != OK:
			break
		var cmd: int = got[1][0]
		if cmd == 0:
			for g in games:
				g.yeni_top()
			tcp.put_data(_observe_all(games).to_byte_array())
		elif cmd == 1:
			got = tcp.get_data(n)
			if got[0] != OK:
				break
			var actions: PackedByteArray = got[1]
			var events := PackedFloat32Array()
			var done := PackedByteArray()
			var results := PackedInt32Array()
			done.resize(n)
			results.resize(n)
			for i in n:
				var g = games[i]
				g.step(actions[i])
				events.append_array(g.events())
				if g.kacirdi or g.kazandi:
					done[i] = 1
					results[i] = 1 if g.kazandi else 0
					g.yeni_top()
			var out := _observe_all(games).to_byte_array()
			out.append_array(events.to_byte_array())
			out.append_array(done)
			out.append_array(results.to_byte_array())
			tcp.put_data(out)
		else:
			break
	tcp.disconnect_from_host()


func _observe_all(games: Array) -> PackedFloat32Array:
	var obs := PackedFloat32Array()
	for g in games:
		obs.append_array(g.observe())
	return obs
