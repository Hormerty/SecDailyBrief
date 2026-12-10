# What the suite defends against

This page lists the **adversarial cases** the project has decided to care about — the inputs and
situations that are not happy paths — and, for each one, the test that fixes it. It exists
because a case that is not written down is not tested, and because a reviewer asked (issue #94,
from the external review's item 16) which risks had a test and which did not.

A case with no test is named as such in the last section, with the reason and, when there is one,
the issue that carries it.

## The secret pipe

The parent writes the five secrets as JSON on the child's standard input; `__main__` reads it
before importing the engine. Every case below lives in `tests/test_secrets_tube.py`.

| Case | Test |
|---|---|
| The five keys arrive and the child's environment does not carry them | `test_les_secrets_arrivent_par_le_tube_pas_par_l_environnement` |
| A key outside the five is ignored — a pipe cannot rewrite `CONFIG_FILE` | `test_le_point_d_entree_n_accepte_que_les_cinq_cles` |
| Invalid JSON drops everything | `test_le_point_d_entree_ignore_un_json_invalide` |
| A terminal is not read (reading it would block) | `test_le_point_d_entree_ignore_un_terminal`, `test_un_descripteur_zero_terminal_n_est_pas_lu` |
| A `--windowed` binary has no `sys.stdin`; the pipe is descriptor 0 | `test_le_binaire_fenetre_lit_le_descripteur_zero_quand_stdin_est_none` |
| Exactly 64 KiB is accepted whole | `test_une_charge_de_exactement_64_kio_est_acceptee` |
| 64 KiB plus one byte is dropped whole | `test_un_octet_de_plus_que_64_kio_perd_le_lot`, `test_un_tube_de_plus_de_64_kio_perd_tout_plutot_que_la_moitie` |
| A value longer than the bound drops the whole batch | `test_une_valeur_trop_longue_perd_le_lot_entier` |
| A value at the bound is accepted, on the longest key name | `test_une_valeur_a_la_borne_est_acceptee` |
| A value carrying a NUL byte drops the whole batch | `test_une_valeur_avec_octet_nul_perd_le_lot_entier` |
| A value that cannot be encoded drops the whole batch | `test_une_valeur_incodable_perd_le_lot_entier` |
| Astral characters count as two units, like Windows counts them | `test_une_valeur_hors_bmp_compte_double` |
| The realistic five-key payload fits far below the cap | `test_la_charge_reelle_des_cinq_secrets_tient_sous_le_plafond` |
| `--verifier-tube` answers 0 or 3, never a value | `test_le_mode_verification_du_tube_rend_un_code` |

## The configuration and the secrets at rest

| Case | Test |
|---|---|
| A field outside its range is refused, and the faulty ones are named | `tests/test_config.py::test_validation_signale_les_champs_fautifs`, `test_validation_refuse_une_fenetre_trop_large` |
| A key whose shape is wrong is refused (NVD UUID, GitHub token, Ransomware.live) | `tests/test_config.py::test_une_cle_nvd_qui_n_est_pas_un_uuid_est_refusee`, `test_un_jeton_github_qui_n_a_pas_la_forme_est_refusee`, `test_une_cle_ransomware_tronquee_est_refusee` |
| No secret is ever written into `config.json` by the code | `tests/test_config.py::test_aucun_secret_dans_les_reglages` |
| A write of the configuration leaves no temporary residue | `tests/test_config.py::test_ecriture_atomique_sans_residu` |
| A key left in `config.json` in clear by an older version is migrated | `tests/test_app_smoke.py::test_les_cles_en_clair_de_config_json_migrent_au_demarrage` |
| A migration that fails leaves the key in place rather than losing it | `tests/test_app_smoke.py::test_une_migration_ratee_laisse_la_cle_dans_config_json` |
| The settings window refuses an invalid configuration before launching a run | `tests/test_app_smoke.py::test_le_panneau_refuse_une_configuration_invalide_avant_de_lancer` |
| A perimeter file that is not an object is refused | `tests/test_perimetre.py::test_un_fichier_qui_n_est_pas_un_objet_est_refuse` |

## The lock and concurrent runs

| Case | Test |
|---|---|
| A second execution is refused while one runs | `tests/test_runner.py::test_execution_refusee_si_une_autre_tourne` |
| An abandoned lock does not block the next run | `tests/test_historique.py::test_un_verrou_abandonne_ne_bloque_pas` |
| Writing the history waits for the lock instead of losing the entry | `tests/test_historique.py::test_enregistrer_attend_que_le_verrou_se_libere` |

## The network and the preflight

| Case | Test |
|---|---|
| No network at all: the run is postponed, not failed | `tests/test_runner.py::test_execution_reportee_sans_reseau` |
| One witness answering is enough | `tests/test_runner.py::test_reseau_disponible_des_qu_une_source_repond` |
| Every witness failing means no network | `tests/test_runner.py::test_reseau_indisponible_quand_tout_echoue` |

## The alert channels

| Case | Test |
|---|---|
| An http webhook refused at the dialog writes nothing | `tests/test_app_smoke.py::test_un_webhook_http_refuse_n_ecrit_rien` |
| An http webhook in the settings is signalled | `tests/test_webhook_http.py::test_un_webhook_http_actif_est_signale` |
| An address without https, an improbable Telegram token, an empty chat id are refused | `tests/test_canaux.py::test_une_adresse_sans_https_est_refusee`, `test_un_jeton_telegram_improbable_est_refuse`, `test_un_identifiant_de_conversation_vide_est_refuse` |

## The state files

| Case | Test |
|---|---|
| A corrupted history file does not raise | `tests/test_historique.py::test_un_fichier_abime_ne_leve_pas` |
| An unreadable history raises instead of being silently emptied | `tests/test_historique.py::test_un_fichier_illisible_leve_au_lieu_de_rendre_vide` |
| The history stays bounded | `tests/test_historique.py::test_l_historique_est_borne` |

## The pinned engine

| Case | Test |
|---|---|
| A different fingerprint is refused | `tests/test_engine_loader.py::test_une_empreinte_differente_est_refusee` |
| A tampered engine is not executed | `tests/test_engine_compat.py::test_un_moteur_trafique_n_est_pas_execute`, `tests/test_engine_compat.py::test_un_moteur_modifie_est_refuse` |
| A run refuses a non-conforming engine | `tests/test_engine_compat.py::test_une_execution_refuse_un_moteur_non_conforme` |
| A pre-imported `veille` cannot shadow the pinned one in the frozen binary | `tests/test_engine_loader.py::test_un_veille_deja_importe_est_refuse_en_fige` |

## The published archives

Since 1.8.31 the release workflow opens **all four** archives before publishing
(`.github/workflows/release.yml`, jobs `windows` and `linux`): it extracts each one, writes a
known payload on the binary's standard input and requires `--verifier-tube` to answer 0 for the
full payload and 3 for a partial one. A portable archive that does not start, or a binary that
lost its pipe reading, therefore fails the build rather than the download.

## Not covered, and why

- **A longer stream whose first 64 KiB form a complete document is read whole.** The cap bounds
  the read, not the payload; the parent writes one document and closes. Named in the comment
  above `TAILLE_MAX_TUBE`, in `src/secdailybrief/__main__.py`.
- **The Linux plaintext fallback** — what the interface says, what consent it asks, what the
  documentation claims — has no test because the behaviour is not decided yet: issue #92.
- **A false negative in the network preflight** (witnesses blocked behind a proxy while the
  network works) is measured by nothing yet: issue #93.
- **A `config.json` corrupt at the executable's startup** (as opposed to a field failing
  validation) is not tested; the validation of fields is.
- **The graphical interface itself** is covered by smoke tests (`tests/test_app_smoke.py`) but not
  by screenshots or by a real window on a real desktop.
