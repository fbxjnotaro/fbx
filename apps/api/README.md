# [FBXAPI - FastAPI & Stripe](https://fbxapi.com) `AI & Machine learning`

Functional Box API for payment gateway, AI and Machine Learning.

> Roadmap & Features

| Status | Item | info |
| --- | --- | --- |
| ✅ | **FastAPI** | For `backend logic` |
| ✅ | **Stripe** | `Payment processor` |
| ✅ | **Brain**| AI `Recurrent neural networks` |
| ✅ | **TensorFlow** | `Machine Learning` - see [link](https://www.tensorflow.org/learn) |
| ✅ | **Spacy** | `Neural Language processing` - see [link](https://spacy.io/) |
| ✅ | **Deployment** | `Docker` |
| ❌ | **CI/CD** | Render Deployment Platform |

<br />

## ✨ Quick Start in `Docker`

> 👉 **Step 1** - Download the code from the GH repository (using `GIT`)

```bash
$ git clone https://github.com/functionalbox/api.git fbxapi
$ cd fbxapi
```

<br />

> 👉 **Step 2** - Start the APP in `Docker`

```bash
$ docker-compose up --build
```

Visit `http://localhost` in your browser. The app should be up & running.

<br />

## ✨ Manual Build

The process is basically the usual set up for any Python app: `environment` set up, `dependencies` install, and `bootstrap`.

<br />

> 👉 **Step 1** - `Download the code` from the GH repository (using `GIT`)

```bash
$ git clone https://github.com/functionalbox/api.git fbxapi
$ cd fbxapi
```

<br />

> 👉 **Step 2** - Rename `env.sample` to `.env` and provide the Stripe Secrets

- Edit `STRIPE_SECRET_KEY` - provided by Stripe Platform
- Edit `STRIPE_PUBLISHABLE_KEY` - provided by Stripe Platform

<br />

> 👉 **Step 3** - `Install dependencies`

```bash
$ virtualenv env
$ source env/bin/activate
$ pip install -r requirements.txt
```

<br />

> 👉 **Step 4** - `Start the App`

```bash
$ cd app
$ uvicorn main:app --reload
```

Visit `http://localhost:8000` in your browser. For another port, use `--port 8099` directive.

<br />

## ✨ Credits & Links

- [FastAPI Framework](https://fastapi.tiangolo.com/) - The official website
- [Stripe Dev Tools](https://stripe.com/docs/development) - official docs

<br />

---
[Functional Box](https://functionalbox.com) `FBXAPI` - Business & Partner [api](https://fbxapi.com).
