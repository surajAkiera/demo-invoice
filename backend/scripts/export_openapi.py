#!/usr/bin/env python3
"""
Export OpenAPI spec from the Aarama FastAPI app.

Usage:
  python scripts/export_openapi.py                # JSON to stdout
  python scripts/export_openapi.py --yaml          # YAML to stdout
  python scripts/export_openapi.py -o openapi.json # save to file
  python scripts/export_openapi.py -o openapi.yaml --yaml
"""
import argparse
import json
import os
import sys

# Ensure test mode so we don't connect to real DB
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///noop.db")
os.environ.setdefault("AARAMA_ENV", "export")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")

from app.main import app


def main():
    parser = argparse.ArgumentParser(description="Export Aarama OpenAPI spec")
    parser.add_argument("-o", "--output", help="Output file path")
    parser.add_argument("--yaml", action="store_true", help="Output as YAML")
    args = parser.parse_args()

    spec = app.openapi()

    # Enrich with server info
    spec["servers"] = [
        {"url": "https://api.aarama.ae", "description": "Production"},
        {"url": "http://localhost:8000", "description": "Local Development"},
    ]

    if args.yaml:
        try:
            import yaml
            output = yaml.dump(spec, default_flow_style=False, sort_keys=False)
        except ImportError:
            print("PyYAML not installed. Use: pip install pyyaml", file=sys.stderr)
            sys.exit(1)
    else:
        output = json.dumps(spec, indent=2, ensure_ascii=False)

    if args.output:
        with open(args.output, "w") as f:
            f.write(output)
        print(f"OpenAPI spec exported to {args.output}", file=sys.stderr)
        print(f"  Paths: {len(spec.get('paths', {}))}", file=sys.stderr)
        print(f"  Schemas: {len(spec.get('components', {}).get('schemas', {}))}", file=sys.stderr)
    else:
        print(output)


if __name__ == "__main__":
    main()
