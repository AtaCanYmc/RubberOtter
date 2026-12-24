# RubberOtter Web API in Bruno

Open this folder as a collection in Bruno and select the **Local** environment. It targets the Flask API at `http://127.0.0.1:8080`. Use a different port in `baseUrl` if the site preview already occupies 8080.

Install the `web` extra and start the API with a private `RUBBEROTTER_API_TOKEN` in your shell environment.

```sh
python -m pip install -e './python[web]'
python -c 'from rubberotter.web import run_server; run_server()'
```

Set `apiToken` to the same value in Bruno's local **Secrets** tab. The collection inherits Bearer authentication. The HTML dashboard is public.

Start with **Health** and **Status**. **Scan** uses the host's USB and Bluetooth discovery. Use the **Session** folder one request at a time to open or close a test-device connection. The macro list requests are deprecated and always return `501`.

The **Device actions** folder defaults to `X-Confirm-Action: false`. For an intentional action on your own test device, edit that request's header to `true`, check the target and body, and send the request individually. Restore the header to `false` afterward. The checked-in macro slot and BLE name fields are empty to require an explicit choice.

For a CLI smoke check with your already configured token, run read-only status and health:

```sh
cd bruno
bru run 'Read only/Health.bru' 'Read only/Status.bru' --env Local --env-var "apiToken=$RUBBEROTTER_API_TOKEN"
```
