# PLU code dataset

`plu_codes.json` maps IFPS Price Look-Up (PLU) codes to produce descriptions.
1520 four-digit codes, the full set of assignments published by the
International Federation for Produce Standards.

- Upstream: <https://github.com/ankane/plu> (`plu_codes.json`), MIT licence,
  Copyright (c) 2013-2026 Andrew Kane.
- Retrieved: 2026-09-16.
- Underlying assignments are maintained by IFPS: <https://www.ifpsglobal.com/plu-codes-search>.

## Code structure

| Form | Meaning |
| --- | --- |
| `4011` | Four-digit code; conventionally grown |
| `94011` | Same commodity, prefixed `9`; certified organic |
| `84011` | Same commodity, prefixed `8`; retired GMO prefix, no longer assigned |

Only the four-digit form is stored. `foodtaste_api.produce.plu` derives the
organic and retired-prefix cases from it.

## Refreshing

```bash
curl -sSfo data/plu/plu_codes.json https://raw.githubusercontent.com/ankane/plu/master/plu_codes.json
python3 -m pytest services/api/tests/produce -q
```

The commodity mapping in `foodtaste_api.produce.plu` is keyed on description
text, so a refresh can change which codes resolve. `tests/produce/test_plu.py`
asserts coverage over the codes that matter for Australian retail; run it after
any refresh.
