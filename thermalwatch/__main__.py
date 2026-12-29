"""Run from the checkout with python -m thermalwatch."""
import argparse
import subprocess
import sys
from pathlib import Path

from .demo import run
from .inventory import describe, discover


def main():
    parser = argparse.ArgumentParser(prog='thermalwatch')
    # Require an explicit command so opening the tool never starts a recording by accident.
    commands = parser.add_subparsers(dest='command', required=True)
    demo = commands.add_parser('demo', help='Write a synthetic recording to a new folder')
    # Convert the destination to a Path here so the recorder can work with folders directly.
    demo.add_argument('--out', type=Path, default=Path('output/demo'))
    commands.add_parser('inventory', help='List Windows hardware without recording')
    args = parser.parse_args()
    try:
        if args.command == 'demo':
            run(args.out)
        else:
            # A partial scan remains useful. Keep warnings separate from device output.
            devices, warnings = discover()
            for warning in warnings:
                print(warning, file=sys.stderr)
            # Warnings alone are recoverable. An empty inventory needs a failing exit status.
            if not devices:
                parser.error('No hardware identified. Check the query messages above.')
            print('Windows inventory only. Temperature support has not been tested.')
            for device in devices:
                print(describe(device))
    # Point the user to a fresh destination instead of reusing a previous session folder.
    except FileExistsError:
        parser.error('Destination already exists. Choose a new folder with --out.')
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.error(str(error))


# Run the command line only when this module is the entry point.
if __name__ == '__main__':
    main()
