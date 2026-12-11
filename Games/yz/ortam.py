"""Eğitim tarafı: Godot oyununu Stable-Baselines3 ortamı olarak açar ve eğitilen ağı oyuna geri yazar.

Godot ekransız (--headless) başlar, buradaki sunucuya bağlanır ve aynı anda N oyun oynatır.
Mesaj biçimi oyun tarafındaki trainer.gd dosyasının başında yazılı.
"""
import base64
import datetime
import json
import os
import socket
import struct
import subprocess
import time

import numpy as np
import torch
from gymnasium import spaces
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.vec_env import VecEnv, VecMonitor

from . import godot


def godot_ortami(oyun="Snake-Game", oyun_sayisi=64, tohum=1):
    """Oyunu ekransız açar; Stable-Baselines3'ün anladığı, aynı anda `oyun_sayisi` oyun oynanan bir ortam döner."""
    torch.set_num_threads(1)
    return VecMonitor(GodotVecEnv(godot.GODOT, os.path.join(godot.KOK, oyun), oyun_sayisi, tohum), info_keywords=("score",))


class Ilerleme(BaseCallback):
    """Eğitim boyunca 20 kez son 100 oyunun ortalama skorunu yazar."""

    def __init__(self, adim):
        super().__init__()
        self.her = max(adim // 20, 8192)
        self.sonraki, self.baslangic = self.her, time.time()

    def _on_step(self):
        return True

    def _on_rollout_end(self):
        if self.num_timesteps >= self.sonraki:
            self.sonraki += self.her
            skorlar = [e["score"] for e in self.model.ep_info_buffer]
            if skorlar:
                print(f"{self.num_timesteps:>9,} adım  ortalama skor {np.mean(skorlar):5.1f}  "
                      f"en iyi {max(skorlar):3d}  ({time.time() - self.baslangic:4.0f} sn)", flush=True)


def beyni_kaydet(model, oyun="Snake-Game", yol=None, ad=None):
    """Politika ağını oyunun okuduğu brain.json'a yazar (varsayılan: oyunun web sürümünün yanına)."""
    yol = yol or os.path.join(godot.WEB, oyun, "brain.json")
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    skorlar = [e["score"] for e in model.ep_info_buffer]
    adim = f"{model.num_timesteps:,}".replace(",", ".")
    ad = ad or f"{datetime.date.today():%d.%m.%Y} eğitimi, {adim} adım, ortalama skor {np.mean(skorlar):.1f}"
    policy = model.policy
    katmanlar = [m for m in list(policy.mlp_extractor.policy_net) + [policy.action_net] if isinstance(m, torch.nn.Linear)]
    veri = {"name": ad, "layers": [{"shape": list(k.weight.shape), "w": _b64(k.weight), "b": _b64(k.bias),
                                    "act": "tanh" if i < len(katmanlar) - 1 else "none"} for i, k in enumerate(katmanlar)]}
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Kaydedildi: {ad}. Dosyadaki ağ PyTorch'takiyle aynı hamleleri seçiyor: {_ayni_mi(model, yol):.0%}")


def _b64(t):
    return base64.b64encode(np.ascontiguousarray(t.detach().cpu().numpy(), dtype="<f4").tobytes()).decode()


def _ayni_mi(model, yol):
    obs = np.array([model.observation_space.sample() for _ in range(2000)]).round()
    x = obs
    for k in json.load(open(yol, encoding="utf-8"))["layers"]:
        x = x @ np.frombuffer(base64.b64decode(k["w"]), "<f4").reshape(k["shape"]).T + np.frombuffer(base64.b64decode(k["b"]), "<f4")
        x = np.tanh(x) if k["act"] == "tanh" else x
    return float(np.mean(x.argmax(1) == model.predict(obs, deterministic=True)[0]))


class GodotVecEnv(VecEnv):
    def __init__(self, godot_yolu, proje, n_envs=64, seed=1):
        server = socket.socket()
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        server.settimeout(1)
        port = server.getsockname()[1]
        self.proc = subprocess.Popen([godot_yolu, "--headless", "--path", proje, "--",
                                      "--train", f"--port={port}", f"--n={n_envs}", f"--seed={seed}"])
        for _ in range(120):
            try:
                self.sock, _ = server.accept()
                break
            except socket.timeout:
                if self.proc.poll() is not None:
                    raise RuntimeError("Godot kapandı: oyunun kodunda hata olabilir")
        else:
            raise RuntimeError("Godot bağlanmadı")
        server.close()
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        n, self.obs_size, n_actions = struct.unpack("<3i", self._recv(12))
        assert n == n_envs, (n, n_envs)
        super().__init__(n, spaces.Box(0.0, 1.0, (self.obs_size,), np.float32), spaces.Discrete(n_actions))
        self._actions = None

    def _recv(self, size):
        buf = bytearray()
        while len(buf) < size:
            chunk = self.sock.recv(size - len(buf))
            if not chunk:
                raise ConnectionError("Godot bağlantıyı kapattı")
            buf += chunk
        return bytes(buf)

    def _read(self, dtype, count):
        return np.frombuffer(self._recv(count * np.dtype(dtype).itemsize), dtype).copy()

    def reset(self):
        self.sock.sendall(b"\x00")
        return self._read(np.float32, self.num_envs * self.obs_size).reshape(self.num_envs, self.obs_size)

    def step_async(self, actions):
        self._actions = np.asarray(actions, dtype=np.uint8)

    def step_wait(self):
        n = self.num_envs
        self.sock.sendall(b"\x01" + self._actions.tobytes())
        obs = self._read(np.float32, n * self.obs_size).reshape(n, self.obs_size)
        rewards = self._read(np.float32, n)
        dones = self._read(np.uint8, n).astype(bool)
        scores = self._read(np.int32, n)
        infos = [{"score": int(scores[i])} if dones[i] else {} for i in range(n)]
        return obs, rewards, dones, infos

    def close(self):
        try:
            self.sock.sendall(b"\x02")
            self.sock.close()
        except OSError:
            pass
        self.proc.wait(timeout=10)

    def get_attr(self, attr_name, indices=None):
        return [getattr(self, attr_name, None)] * len(self._get_indices(indices))

    def set_attr(self, attr_name, value, indices=None):
        setattr(self, attr_name, value)

    def env_method(self, method_name, *args, indices=None, **kwargs):
        return [None] * len(self._get_indices(indices))

    def env_is_wrapped(self, wrapper_class, indices=None):
        return [False] * len(self._get_indices(indices))
