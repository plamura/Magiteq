# Primer clickable demo

## Try it
Download `index.html` and open it in a modern browser. No installation, server, account,
API key, build step or internet connection is required. GitHub's code view does not run the demo.

Choose **Prova la demo** / **Try the demo**, meet Lumi, select a protagonist, setting and mystery,
then make two story choices. Italian and English can be switched at every stage. Use
**Per i grandi** / **For grown-ups** to see the demonstration and data-handling explanation.

The filename `index.html` is the entire runnable application; the test files are optional.

## Implemented
- Italian and English UI and authored stories; locale resources separate from state/render logic.
- Two protagonists, three places, two mysteries, two discovery choices and two solutions.
- 48 story paths per language (96 including both languages), sharing authored passages.
- Language switching preserves story state. Back, pause/resume and restart controls.
- Responsive phone/tablet CSS, native controls, focus styles and live-region updates.
- No network calls, audio, accounts, tracking, persistent storage or free-text data collection.
- Reload clears choices. A fresh page starts in Italian.

Lumi's name and appearance are provisional. No child nickname is collected in this version.
All story content is authored fiction; this is not live AI, voice, an Android package,
lasting memory, or a production parent-control system. No service costs or deployments were activated.

## Checks
Run the dependency-free state/render checks:

```sh
node primer/demo/check-logic.cjs
```

Result on 17 September 2026: all 96 paths, 16 distinct final passages, locale key parity,
state preservation during language switches, back, pause, resume and reset passed.
These checks use a minimal document stub and do not establish browser layout or accessibility.

`check.cjs` provides additional Playwright browser checks and screenshots for 320, 390,
768 and 1024 px widths. Requires Playwright plus its Chromium installation:

```sh
node primer/demo/check.cjs
```

Browser checks were not run: Chromium was absent and its download timed out in the build environment.
Visual inspection, keyboard/screen-reader review and Android device testing remain outstanding.
No PNG screenshots are claimed or included.

## Review questions
1. Does Lumi's tone feel warm and age-appropriate?
2. Do the choices invite curiosity and feel consequential?
3. Does switching Italian/English feel natural?
4. Is the distinction between this scripted demo and future live conversation clear?

Review with adults first. The provisional audience is 7–10; a child pilot has not been cleared.
Future language expansion needs reviewed text and behaviour, not merely another selector option.
