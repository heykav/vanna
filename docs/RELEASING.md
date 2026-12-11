# Releasing to PyPI

Nothing has been uploaded yet. These are the steps for the maintainer.

Distribution name: `vanna-greeks` (free on PyPI at the time of writing; `vanna` is taken
by an unrelated project). Import name stays `vanna`.

1. Bump `__version__` in `vanna/__init__.py` and add a dated section to `CHANGELOG.md`.
2. Build and check:
   ```bash
   python -m pip install --upgrade build twine
   rm -rf dist && python -m build
   python -m twine check --strict dist/*
   ```
3. Optional dry run on TestPyPI (needs a TestPyPI account and API token):
   ```bash
   python -m twine upload --repository testpypi dist/*
   pip install -i https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple vanna-greeks
   ```
4. Upload to PyPI (needs a PyPI account with 2FA and an API token scoped to the project):
   ```bash
   python -m twine upload dist/*
   ```
5. Tag and push: `git tag v0.1.0 && git push origin v0.1.0`, then create a GitHub release.

Later, a GitHub Actions workflow with PyPI Trusted Publishing can replace the token.
