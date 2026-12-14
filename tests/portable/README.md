Synthetic fixture sources only; no DOSLAB access. Install the package, then run
unittest discovery here. See docs/evidence/README.md.

The package under test comes from the installation (or from a declared
`PYTHONPATH=src` in a source run). No test module or imported tool adds
`<checkout>/src` to `sys.path`: that would let import order decide whether the
wheel or the checkout is executed. Check the property with
`python tools/check_test_origins.py`, and record whether it reported an
`installed` or a `checkout` origin. A `checkout-shadow` or `external` origin is a
failed run, not an installation. See
[docs/ci/selection-tiers.md](../../docs/ci/selection-tiers.md#test-origins-installed-package-versus-checkout).
