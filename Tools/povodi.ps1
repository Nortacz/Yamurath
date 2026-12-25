# Vyreze do zvedajici se zeme ricni udoli (stream power law, implicitni reseni po proudu). Vola make_mountains.py
# povodi.ps1 -Dir slozka -N 768 -Cell 10.4 -Steps 60 -Dt 1e5 -K 1e-5 ; h.bin a u.bin jsou float32, u = zdvih m/rok, u < 0 = pevna zem
param([string]$Dir, [int]$N, [double]$Cell, [int]$Steps, [double]$Dt, [double]$K, [double]$Steep = 0.8)
Add-Type -TypeDefinition @'
using System;
using System.IO;
public static class Povodi
{
    static float[] Load(string path, int n) { var b = File.ReadAllBytes(path); var a = new float[n]; Buffer.BlockCopy(b, 0, a, 0, n * 4); return a; }
    static void Save(string path, float[] a) { var b = new byte[a.Length * 4]; Buffer.BlockCopy(a, 0, b, 0, b.Length); File.WriteAllBytes(path, b); }
    static float[] key; static int[] heap; static int size;
    static void Push(int v) { int i = size++; while (i > 0) { int p = (i - 1) / 2; if (key[heap[p]] <= key[v]) break; heap[i] = heap[p]; i = p; } heap[i] = v; }
    static int Pop()
    {
        int top = heap[0], v = heap[--size], i = 0;
        while (true) { int c = 2 * i + 1; if (c >= size) break; if (c + 1 < size && key[heap[c + 1]] < key[heap[c]]) c++; if (key[heap[c]] >= key[v]) break; heap[i] = heap[c]; i = c; }
        heap[i] = v; return top;
    }
    public static void Run(string dir, int n, double cell, int steps, double dt, double k, double steep)
    {
        int all = n * n; var h = Load(dir + "/h.bin", all); var u = Load(dir + "/u.bin", all); var rnd = new Random(5);
        key = h; heap = new int[all]; var order = new int[all]; var to = new int[all]; var area = new float[all]; var seen = new bool[all];
        int[] dx = { 1, -1, 0, 0, 1, 1, -1, -1 }, dy = { 0, 0, 1, -1, 1, -1, 1, -1 };
        for (int s = 0; s < steps; s++)
        {
            // jezera se zaplni od kraje, takze voda vzdycky nekam dotece; poradi je zaroven od nejnizsi
            Array.Clear(seen, 0, all); size = 0; int count = 0;
            for (int i = 0; i < all; i++) { int x = i % n, y = i / n; if (u[i] < 0 || x == 0 || y == 0 || x == n - 1 || y == n - 1) { seen[i] = true; Push(i); } }
            while (size > 0)
            {
                int i = Pop(), x = i % n, y = i / n; order[count++] = i;
                for (int d = 0; d < 8; d++)
                {
                    int a = x + dx[d], b = y + dy[d]; if (a < 0 || b < 0 || a >= n || b >= n) continue;
                    int j = b * n + a; if (seen[j]) continue;
                    seen[j] = true; if (h[j] <= h[i]) h[j] = h[i] + 0.002f + (float)rnd.NextDouble() * 0.002f; Push(j);
                }
            }
            for (int i = 0; i < all; i++)
            {
                int x = i % n, y = i / n; to[i] = i; double best = 0; area[i] = (float)(cell * cell);
                if (u[i] < 0 || x == 0 || y == 0 || x == n - 1 || y == n - 1) continue;
                for (int d = 0; d < 8; d++)
                {
                    int j = i + dx[d] + dy[d] * n; double fall = (h[i] - h[j]) / (d < 4 ? 1 : 1.4142) * (0.75 + 0.5 * rnd.NextDouble());
                    if (fall > best) { best = fall; to[i] = j; }
                }
            }
            for (int q = all - 1; q >= 0; q--) { int i = order[q]; if (to[i] != i) area[to[i]] += area[i]; }
            for (int q = 0; q < all; q++)
            {
                int i = order[q], j = to[i]; if (i == j) continue;
                double far = Math.Abs(i - j) == 1 || Math.Abs(i - j) == n ? cell : cell * 1.4142;
                double f = k * dt * Math.Sqrt(area[i]) / far, v = (h[i] + u[i] * dt + f * h[j]) / (1 + f);
                h[i] = (float)Math.Min(v, h[j] + far * steep * (1 + 0.45 * rnd.NextDouble()));
            }
        }
        Save(dir + "/h.bin", h); Save(dir + "/a.bin", area);
    }
}
'@
[Povodi]::Run($Dir, $N, $Cell, $Steps, $Dt, $K, $Steep)
