# Installation

onesms-sdk needs Python 3.10 or newer and depends only on
[httpx](https://www.python-httpx.org/).

## Install from the repository

=== "pip"

    ```bash
    pip install git+https://github.com/martian56/onesms-sdk.git
    ```

=== "uv"

    ```bash
    uv add git+https://github.com/martian56/onesms-sdk.git
    ```

## Pin a version

To stay on a specific tag or commit, add it after the URL:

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
