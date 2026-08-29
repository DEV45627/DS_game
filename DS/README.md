# DS Dungeon

DS Dungeon is a Pygame data-structures adventure. The desktop version runs
with `dungeon_main.py`. The Vercel deployment compiles the same game to
WebAssembly with `pygbag` and serves it as a static site.

## Run Locally

```bash
python3 -m pip install -r requirements.txt
python3 dungeon_main.py
```

## Deploy To Vercel

Push this project to GitHub, import the repository in Vercel, and deploy. The
checked-in `vercel.json` automatically uses `vercel-build.sh` and publishes
the generated `dist` directory.

The Vercel project can also be deployed from the CLI:

```bash
npm install --global vercel
vercel login
vercel
vercel --prod
```

The first build downloads the Pygbag WebAssembly runtime and may take a few
minutes. The browser version keeps saves in its local browser filesystem, so
progress is specific to that browser and device.

## Controls

- Move with WASD, arrow keys, or the on-screen joystick.
- Press E or tap USE near a station.
- Press H or I to open the concept brief.
- After three invalid actions, press R or choose RESTART LEVEL.
