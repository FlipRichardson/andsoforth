# config

Show configuration, read at startup and validated with Pydantic (a broken file fails immediately).

| File | Content |
|---|---|
| `show.yaml` | name, hosts, style rules, banned phrases |
| `cast.yaml` | character cards (Nora, Theo, Iris) |
| `profiles.yaml` | episode profiles: format, length, listener mode, banter, cold open |
| `pipeline.yaml` | model and temperature per pipeline step |
| `channels/<slug>.yaml` | one file per channel: name, colour, default profile, feed title |

The files arrive in milestone 1, step 1.3.
