"""Constrained stochastic harmony and phrase generation, independent of I/O."""
import random
import secrets


class Composer:
    def __init__(self, seed=None):
        self.seed = secrets.randbits(64) if seed is None else seed
        self.random = random.Random(self.seed)
        self.previous = ()
        self.degree = 0
        self.motif = []
        self.step = 0

    def harmony(self, root, tension):
        scale = (0, 2, 3, 5, 7, 8, 10) if tension > .55 else (0, 2, 4, 6, 7, 9, 11)
        degree = (self.degree + self.random.choice((1, 2, 3, 4, 5, 6))) % 7
        def pitch(index): return root + scale[index % 7] + 12 * (index // 7)
        # Diatonic third stacks, with varying seventh/ninth/eleventh extensions.
        steps = [0, 2, 4] + self.random.sample([6, 8, 10], self.random.choice((1, 2)))
        candidates = []
        for _ in range(18):
            notes = sorted({pitch(degree + i) + self.random.choice((-12, 0, 12)) for i in steps})
            if len(notes) != len(steps) or not all(24 <= n <= 108 for n in notes): continue
            if notes[-1] - notes[0] > 36 or any(b-a < 3 for a,b in zip(notes,notes[1:])): continue
            if tuple(notes) == self.previous: continue
            cost = sum(min(abs(n-p) for p in self.previous) for n in notes) if self.previous else 0
            candidates.append((cost + self.random.uniform(0, 12), notes))
        if candidates:
            chord = min(candidates, key=lambda candidate:candidate[0])[1]
        else:
            chord = sorted({pitch(degree+i)-12 for i in (0,4,6,9)})
            chord = [max(24,min(108,n)) for n in chord]
        self.degree = degree
        self.previous = tuple(chord)
        bass = pitch(degree) - 12
        while bass > 55: bass -= 12
        bass = max(24, bass)
        return chord, bass, self.random.uniform(8.5, 17.5)

    def phrase_note(self, chord, flow):
        if self.step >= len(self.motif):
            length = self.random.choice((7, 8, 11, 12))
            degree = self.random.randrange(len(chord))
            self.motif = []
            for _ in range(length):
                degree = (degree + self.random.choice((-2, -1, 1, 1, 2))) % len(chord)
                self.motif.append(None if self.random.random() < .24 else degree)
            self.step = 0
        degree = self.motif[self.step]; self.step += 1
        interval = self.random.choice((.32, .43, .43, .57, .86)) * self.random.uniform(.94,1.06)
        if degree is None or self.random.random() > .38 + .55 * flow:
            return None, interval
        note = chord[degree % len(chord)] + self.random.choice((0, 12, 12))
        while note < 60: note += 12
        while note > 96: note -= 12
        return (note, self.random.randint(43, 66) + int(14 * flow),
                self.random.uniform(.18, .65)), interval
