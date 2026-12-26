Checks one saved Estonian reference number and says whether the last digit is the 7-3-1 check digit.

[![Checks](https://github.com/bde-labs/ee-viitenumber-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/ee-viitenumber-check/actions/workflows/checks.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-green)
![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```bash
uvx --from git+https://github.com/bde-labs/ee-viitenumber-check ee-viitenumber-check samples/clean.txt
pipx install git+https://github.com/bde-labs/ee-viitenumber-check
python3 -B -m ee_viitenumber_check samples/clean.txt
```

## Example

```text
$ ee-viitenumber-check samples/clean.txt
ee-viitenumber-check 121312952
```

A failing file prints `error bad-check` and exits 1.

## What it checks

The saved file is ASCII digits. The last digit is the check digit. The body is every digit before it, and its length is 1 through 19.

Weights 7, 3, and 1 repeat from the right of the body. Multiply each digit by its weight and add those products as whole numbers. The check digit is the gap from that sum up to the next multiple of ten. When the sum is already a multiple of ten, the check digit is 0.

The published example body `12131295` uses weights 3, 7, 1, 3, 7, 1, 3, 7 from the left. The products are 3, 14, 1, 9, 7, 2, 27, and 35. The product 14 stays 14. The sum is 98, so the check digit is 2. `121312952` passes.

## Scope and non-goals

One saved string only. This tool does not look up a bank, pad an account to a fixed length, build an IBAN, draw a barcode, or generate a list of customer numbers. A space is not a thousands separator. A legal-person registry code is a different number.

## Contributing

Issues, extra fixtures, and pull requests are welcome.
