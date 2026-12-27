import { readFileSync } from "node:fs";

const text = readFileSync("data/pulse_hourly_2025.csv", "utf8");
const [header, ...rows] = text.trim().split("\n");
const cols = header.split(",");
const cityIdx = cols.indexOf("city");
const pmIdx = cols.indexOf("pm2_5");

const totals = new Map<string, { sum: number; n: number }>();
for (const row of rows) {
  const cells = row.split(",");
  if (cells[pmIdx] === "") continue; // sensor outage: no reading
  const t = totals.get(cells[cityIdx]) ?? { sum: 0, n: 0 };
  t.sum += Number(cells[pmIdx]);
  t.n += 1;
  totals.set(cells[cityIdx], t);
}

for (const [city, { sum, n }] of [...totals].sort()) {
  console.log(`${city.padEnd(11)} ${(sum / n).toFixed(1).padStart(5)} µg/m³`);
}
