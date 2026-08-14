# Installation

onesms needs Python 3.10 or newer and depends only on
[httpx](https://www.python-httpx.org/).

## Install from PyPI

=== "pip"

    ```bash
    pip install onesms
    ```

=== "uv"

    ```bash
    uv add onesms
    ```

## Pin a version

To stay on a specific release, pin it:

```bash
pip install onesms==<version>
```

## Install the latest unreleased code

To install straight from the repository, optionally at a tag or commit:

```bash
pip install git+https://github.com/martian56/onesms-sdk.git@<tag-or-commit>
```

## Check it worked

```python
import onesms

print(onesms.__version__)
```

Everything you need is importable from the top-level `onesms` package:

```python
from onesms import AsyncClient, Client, DeliveryStatus, verify_signature
```
