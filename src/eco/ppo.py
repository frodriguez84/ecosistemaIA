"""PPO, el segundo aprendiz ("PPO (fase 3)", en el spec ECOSISTEMA_SOLO; decisión 18).

Un solo cerebro para todos los cuerpos: la red de "El cerebro" (63 → 32 tanh → 7) en torch, más una salida de valor
desde la capa oculta (32 → 1, con los pesos en 0). Arranca con el cerebro al azar del mundo (`Mundo.compartido`).
Va en float64, como el resto del núcleo: con la salida más alta decide lo mismo que `cerebro.decidir`.

En la corrida, cada tick:
1. `decidir(mundo)`, que llama `Mundo.paso` con las entradas ya vistas: si la tanda está llena (256 ticks), la cierra
   con el valor de lo que ven ahora, actualiza la red y le pasa los pesos al mundo (`cambiar_compartido`); después
   sortea las tres decisiones de cada vivo con softmax y guarda lo que vio, lo que eligió, su probabilidad y su valor.
2. `anotar(mundo)`, después del paso: la recompensa de cada uno, (lo comido − lo gastado) / 10, sin lo que paga por un
   hijo, y si terminó: si murió (de hambre o de vejez). Un lugar de los arreglos que toma un recién nacido empieza
   otro episodio.

La tanda se guarda por tick y por lugar de los arreglos (256 × 400): un lugar sin vivo cuenta como terminado y sin
recompensa, así GAE corta solo. Lo que queda de la última tanda al terminar la corrida no se usa.
"""
import numpy as np
import torch
from torch import nn

GRUPOS = ((0, 2), (2, 5), (5, 7))  # avanzar (no, sí), girar (izquierda, nada, derecha) y golpear (no, sí)
EPS_VENTAJAS = 1e-8                # al normalizar las ventajas de un minilote (del código)


class Red(nn.Module):
    """El cerebro compartido: 63 → 32 tanh → 7 salidas, y el valor desde la capa oculta."""

    def __init__(self, p):
        super().__init__()
        self.oculta = nn.Linear(p.entradas, p.oculta, dtype=torch.float64)
        self.salida = nn.Linear(p.oculta, p.salidas, dtype=torch.float64)
        self.valor = nn.Linear(p.oculta, 1, dtype=torch.float64)
        nn.init.zeros_(self.valor.weight)
        nn.init.zeros_(self.valor.bias)

    def forward(self, x):
        h = torch.tanh(self.oculta(x))
        return self.salida(h), self.valor(h).squeeze(-1)


def pesos_a_red(red, pesos, p):
    """Copia a la red los pesos en el formato de `cerebro.py` (un vector de 2.279: la primera capa de 63 × 32 por
    filas, sus sesgos, la segunda de 32 × 7 y sus sesgos). El valor no se toca."""
    e, o, s = p.entradas, p.oculta, p.salidas
    i_b1, i_w2 = e * o, e * o + o
    i_b2 = i_w2 + o * s
    with torch.no_grad():
        red.oculta.weight.copy_(torch.from_numpy(pesos[:i_b1].reshape(e, o).T.copy()))
        red.oculta.bias.copy_(torch.from_numpy(pesos[i_b1:i_w2].copy()))
        red.salida.weight.copy_(torch.from_numpy(pesos[i_w2:i_b2].reshape(o, s).T.copy()))
        red.salida.bias.copy_(torch.from_numpy(pesos[i_b2:].copy()))


def red_a_pesos(red):
    """Los pesos de la red en el formato de `cerebro.py`, para el mundo, el examen y la foto."""
    with torch.no_grad():
        return np.concatenate([red.oculta.weight.T.reshape(-1).numpy(), red.oculta.bias.numpy(),
                               red.salida.weight.T.reshape(-1).numpy(), red.salida.bias.numpy()])


def grupos(logits):
    """Las tres decisiones como distribuciones (softmax de cada grupo de salidas)."""
    return [torch.distributions.Categorical(logits=logits[:, a:b], validate_args=False) for a, b in GRUPOS]


def gae(recompensa, valor, terminado, valor_siguiente, gamma, lam):
    """Las ventajas (GAE) y los retornos de una tanda. `recompensa`, `valor` y `terminado` son (ticks, lugares);
    `valor_siguiente`, el valor de lo que ven al empezar el tick que sigue a la tanda. Terminado no mira el futuro."""
    ventajas = np.zeros_like(recompensa)
    acumulada = np.zeros(recompensa.shape[1])
    siguiente = valor_siguiente
    for t in range(recompensa.shape[0] - 1, -1, -1):
        sigue = 1.0 - terminado[t]
        delta = recompensa[t] + gamma * siguiente * sigue - valor[t]
        acumulada = delta + gamma * lam * sigue * acumulada
        ventajas[t] = acumulada
        siguiente = valor[t]
    return ventajas, ventajas + valor


class PPO:
    """El aprendiz de una corrida de PPO, sobre un `Mundo(..., compartido=True)`."""

    def __init__(self, mundo, semilla):
        p = mundo.p
        # Misma semilla, mismos CSV: torch en un solo hilo (con más, el orden de las sumas puede cambiar)
        torch.manual_seed(semilla)
        torch.set_num_threads(1)
        torch.use_deterministic_algorithms(True)
        self.p = p
        self.red = Red(p)
        pesos_a_red(self.red, mundo.compartido, p)
        self.optimizador = torch.optim.Adam(self.red.parameters(), lr=p.ppo_tasa, eps=p.ppo_adam_eps)
        t, n = p.ppo_tanda, p.techo
        self.t = 0  # cuántos ticks lleva la tanda
        self.actuo = np.zeros((t, n), dtype=np.bool_)
        self.obs = np.zeros((t, n, p.entradas))
        self.acciones = np.zeros((t, n, len(GRUPOS)), dtype=np.int64)
        self.logp = np.zeros((t, n))
        self.valor = np.zeros((t, n))
        self.recompensa = np.zeros((t, n))
        self.terminado = np.ones((t, n))
        self.dec = [np.zeros(n, dtype=np.int64) for _ in GRUPOS]
        self.actualizaciones = 0
        self.ultima = {}  # lo de la última actualización, para el log

    def decidir(self, mundo):
        """Las decisiones de los vivos, sorteadas (lo llama `Mundo.paso`). Antes, si la tanda está llena, aprende."""
        vivos = np.flatnonzero(mundo.vivo)
        if self.t == self.p.ppo_tanda:
            self._actualizar(mundo, vivos)
            self.t = 0
        obs = mundo.entradas[vivos]
        with torch.no_grad():
            logits, valor = self.red(torch.from_numpy(obs))
            dist = grupos(logits)
            acciones = torch.stack([d.sample() for d in dist], dim=1)
            logp = sum(d.log_prob(acciones[:, k]) for k, d in enumerate(dist))
        acciones = acciones.numpy()
        t = self.t
        self.actuo[t] = False
        self.actuo[t, vivos] = True
        self.obs[t, vivos] = obs
        self.acciones[t, vivos] = acciones
        self.logp[t, vivos] = logp.numpy()
        self.valor[t] = 0.0
        self.valor[t, vivos] = valor.numpy()
        avanzar, girar, golpear = self.dec
        for d in self.dec:
            d[:] = 0
        avanzar[vivos] = acciones[:, 0]
        girar[vivos] = acciones[:, 1] - 1  # izquierda, nada, derecha: −1, 0, 1
        golpear[vivos] = acciones[:, 2]
        return avanzar, girar, golpear

    def anotar(self, mundo):
        """Después del paso: la recompensa de cada uno y si terminó. Un vivo que actuó tiene 1 de edad o más; uno
        con 0 nació en este tick, en el lugar de uno que murió."""
        t = self.t
        actuo = self.actuo[t]
        self.recompensa[t] = np.where(actuo, (mundo.comido - mundo.gastado) / self.p.ppo_escala, 0.0)
        self.terminado[t] = ~actuo | ~mundo.vivo | (mundo.edad == 0)
        self.t += 1

    def _actualizar(self, mundo, vivos):
        """Cierra la tanda con el valor de lo que ven ahora y actualiza la red: 4 épocas en minilotes de 4.096."""
        p = self.p
        with torch.no_grad():
            _, v = self.red(torch.from_numpy(mundo.entradas[vivos]))
        siguiente = np.zeros(p.techo)
        siguiente[vivos] = v.numpy()
        ventajas, retornos = gae(self.recompensa, self.valor, self.terminado, siguiente, p.ppo_gamma, p.ppo_lambda)
        mascara = self.actuo
        obs = torch.from_numpy(self.obs[mascara])
        acciones = torch.from_numpy(self.acciones[mascara])
        logp_viejo = torch.from_numpy(self.logp[mascara])
        ventajas = torch.from_numpy(ventajas[mascara])
        retornos = torch.from_numpy(retornos[mascara])
        n = obs.shape[0]
        sumas = {"entropia": 0.0, "kl": 0.0, "valor": 0.0}
        pasos = 0
        for _ in range(p.ppo_epocas):
            orden = torch.randperm(n)
            for i in range(0, n, p.ppo_minilote):
                idx = orden[i:i + p.ppo_minilote]
                logits, valor = self.red(obs[idx])
                dist = grupos(logits)
                logp = sum(d.log_prob(acciones[idx, k]) for k, d in enumerate(dist))
                entropia = sum(d.entropy() for d in dist).mean()
                adv = ventajas[idx]
                adv = (adv - adv.mean()) / (adv.std(correction=0) + EPS_VENTAJAS)
                log_razon = logp - logp_viejo[idx]
                razon = torch.exp(log_razon)
                politica = -torch.min(razon * adv, torch.clamp(razon, 1 - p.ppo_recorte, 1 + p.ppo_recorte) * adv)
                perdida_valor = ((valor - retornos[idx]) ** 2).mean()
                perdida = politica.mean() + p.ppo_valor * perdida_valor - p.ppo_entropia * entropia
                self.optimizador.zero_grad()
                perdida.backward()
                nn.utils.clip_grad_norm_(self.red.parameters(), p.ppo_recorte_gradiente)
                self.optimizador.step()
                with torch.no_grad():
                    sumas["entropia"] += float(entropia)
                    sumas["kl"] += float(((razon - 1) - log_razon).mean())
                    sumas["valor"] += float(perdida_valor)
                pasos += 1
        mundo.cambiar_compartido(red_a_pesos(self.red))
        self.actualizaciones += 1
        self.ultima = {c: s / pasos for c, s in sumas.items()} | {"transiciones": n}

    def resumen(self):
        """Una línea para el log de la corrida (no va al CSV)."""
        if not self.ultima:
            return "PPO: todavía sin actualizar"
        u = self.ultima
        return (f"PPO: {self.actualizaciones} actualizaciones; la última, {u['transiciones']} transiciones, entropía "
                f"{u['entropia']:.3f}, KL {u['kl']:.4f}, error del valor {u['valor']:.4f}")
