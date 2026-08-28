# Usage Guide

## Running the application

### Windows (Recommended)

1. Right-click `run_as_admin.bat` → **Run as administrator**
2. Or open **PowerShell as Administrator** and run:

```powershell
cd path\to\pingplot_demo
python pingplot.py
```

### Linux

```bash
sudo python3 pingplot.py
```

---

## Basic workflow

1. Click **Add Host**
2. Enter an IP or domain (example: `8.8.8.8` or `google.com`)
3. Wait for the route to be discovered
4. Click any hop in the table to see its latency graph
5. Use the toolbar under the graph to zoom / pan

---

## Buttons

| Button              | Action                                      |
|---------------------|---------------------------------------------|
| Pause / Resume      | Temporarily stop / continue probing         |
| Force Rediscover    | Run a new traceroute immediately            |
| Intervals           | Change probe interval and timeout           |
| Export CSV          | Save current hop statistics                 |
| Save Graph          | Export the current graph as PNG             |

---

## Tips

- Some hops will always show high loss. This is normal behavior of many routers.
- The **Hybrid** method pings each hop IP directly, which usually gives better results than classic TTL-limited probes.
- For best results always run elevated (Administrator / root).
