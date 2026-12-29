"""Open the offline prototype with a fresh snapshot of Windows hardware."""
import webbrowser
from html import escape
from pathlib import Path

from .inventory import Device, discover

ROOT = Path(__file__).resolve().parents[1]


def render_inventory(devices: list[Device], warnings: list[str]) -> str:
    # Hardware names are data, so escape them before inserting them into HTML.
    lines = []
    for device in devices:
        # Keep every adapter, even if two devices have the same model name.
        group = 'cpu' if device.kind == 'CPU' else 'gpu'
        label = f'{device.kind} · {device.key}'
        lines.append(
            f'<p data-hardware="{group}"><b>{escape(label)}</b>'
            f'<br>{escape(device.model)}</p>'
        )
    if not devices:
        lines.append('<p>No devices were returned by Windows.</p>')
    lines.extend(f'<p>{escape(message)}</p>' for message in warnings)
    lines.append('<p>Inventory only. All temperature and power readings are simulated.</p>')
    return '\n'.join(lines)


def build(root: Path, devices: list[Device], warnings: list[str]) -> Path:
    # Never write personal inventory into the tracked prototype or its source files.
    template = (root / 'prototype/index.html').read_text(encoding='utf-8')
    start, end = '<!-- inventory:start -->', '<!-- inventory:end -->'
    if template.count(start) != 2 or template.count(end) != 2:
        raise ValueError('Update prototype/index.html before using the dashboard command.')
    # Render once so Monitor and Profiles describe the same hardware scan.
    panel = render_inventory(devices, warnings)
    for _ in range(2):
        before, rest = template.split(start, 1)
        template = before + panel + rest.split(end, 1)[1]

    # The snapshot sits one directory below the project root, beside prototype/.
    template = template.replace('href="./styles.css"', 'href="../prototype/styles.css"')
    template = template.replace('src="./script.js"', 'src="../prototype/script.js"')
    dest = root / 'output/dashboard.html'
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(template, encoding='utf-8')
    return dest


def main():
    try:
        devices, warnings = discover()
        # Build a fresh page even after an empty scan to clear old device names.
        page = build(ROOT, devices, warnings)
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error
    print(f'Inventory snapshot saved to {page}')
    print('Only hardware names are detected. The temperature charts use sample data.')
    if not webbrowser.open(page.as_uri()):
        print('Open the saved HTML file manually in your browser.')


if __name__ == '__main__':
    main()
