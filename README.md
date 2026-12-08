<p align="center">
  <img src="./src/currency_converter/static/favicon.ico" width="96" height="96" alt="Currency Converter logo">
</p>

<h1 align="center">Currency Converter</h1>

<p align="center">
  A lightweight web app for converting currencies and viewing recent exchange-rate history.
</p>

<p align="center">
  <a href="https://currency-converter-d1v4.onrender.com">Try the live app</a>
</p>

## Features

- Convert an amount between supported currencies.
- View dated reference rates from [Frankfurter](https://frankfurter.dev/).
- Explore daily rate history for a currency pair with a chart (7–365 days).
- Browse available currency codes and metadata through the API.
- Use the responsive web interface or the JSON API.

## Requirements

- Python 3.12 or later
- [uv](https://docs.astral.sh/uv/getting-started/installation/)

## Run locally

Clone the repository, then from its root directory run:

```bash
uv sync
uv run currency-converter
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser. The development server reloads when source files change.

To run the ASGI app with Uvicorn directly:

```bash
uv run uvicorn currency_converter.app:app --reload
```

For a production-style launch, set `PROD=1` before running the console command. This disables reload and debug mode:

```bash
PROD=1 uv run currency-converter
```

## API

The interactive API documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) while the app is running. All endpoints return JSON.

| Endpoint | Description |
| --- | --- |
| `GET /api/convert` | Convert an amount between two currencies. |
| `GET /api/history` | Get daily reference rates for a currency pair. |
| `GET /api/currencies` | List supported currency codes and metadata. |

### Convert an amount

Parameters are `from_currency` and `to_currency` (three-letter currency codes), plus an optional positive `amount` (defaults to `1`).

```bash
curl 'http://127.0.0.1:8000/api/convert?from_currency=USD&to_currency=INR&amount=25'
```

The response includes the source and target codes, amount, rate, converted result, and the date of the rate.

### Get rate history

`days` is optional and defaults to `30`; it must be between `7` and `365`.

```bash
curl 'http://127.0.0.1:8000/api/history?from_currency=USD&to_currency=INR&days=90'
```

### List currencies

```bash
curl 'http://127.0.0.1:8000/api/currencies'
```

## Exchange-rate data

Rates are fetched from the Frankfurter API when a conversion or history request is made, so those features need an internet connection. Frankfurter provides reference rates; they may differ from the prices offered by banks, card issuers, or currency exchanges. Rates are returned with their observation date.

## Development

Install the project and its dependencies into the uv-managed environment with:

```bash
uv sync
```

Start the app using `uv run currency-converter`. The application is built with FastAPI, Jinja, and Uvicorn; templates and static assets live under `src/currency_converter/`.

## License

This project is licensed under the GNU Affero General Public License v3.0. See [LICENSE](LICENSE) for the full text.
