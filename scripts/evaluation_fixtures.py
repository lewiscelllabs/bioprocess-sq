"""Reconstruct only the two #33 smoke inputs. No corpus generator or method imports."""
import csv
import io
import random


def samples():
    # Matched lots, independent zero-mean assay scatter around a common bias.
    rng = random.Random(33)
    lots = []
    for index in range(8):
        level = 1 + index / 5
        lots.append((index, round(level, 3), round(level + 0.2 + rng.gauss(0, 0.03), 5)))
    yield "lots.csv", ("lot", "supplier", "inhouse"), lots

    # Fixed split independent of all draws. One early screen and endpoint per clone.
    test = set(random.Random(42).sample(range(40), 10))
    rng = random.Random(122)
    clones = []
    for i in range(40):
        density, qp = round(rng.uniform(1, 5), 3), round(rng.uniform(5, 25), 3)
        endpoint = 2 + 0.5 * density + 0.8 * qp + rng.gauss(0, 0.55)
        clones.append((f"C{i:02}", "test" if i in test else "train", density, qp, round(endpoint, 4)))
    yield "clones.csv", ("clone", "split", "early_vcd", "early_qp", "harvest_qp"), clones


def fixtures():
    for name, header, rows in samples():
        stream = io.StringIO()
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
        yield name, stream.getvalue().encode()
