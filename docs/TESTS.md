# What the suite defends against

This page lists the situations the project treats as **adversarial**: the ones where the obvious
path fails, and, for each, the test that fixes it. It is not a map of the suite (747 tests:
723 passed and 24 skipped on Windows; 739 passed and 8 skipped under Linux); it is the short list
of cases someone decided were worth a test, plus what is deliberately not covered.

A case that is not written down is a case nobody tested. The list itself was the second half of
issue #94 (the external review's item 16).

## The secret pipe

The parent writes the secrets as JSON on the child's standard input; `__main__` reads it before
importing the engine. Every test below lives in `tests/test_secrets_tube.py`, unless named
otherwise.

| Case | Test |
|---|---|
| Two of the six keys arrive by the pipe, not in the environment the parent builds for the child | `test_les_secrets_arrivent_par_le_tube_pas_par_l_environnement` |
| Once the engine module is loaded, the secrets leave the child's environment for `SECRETS_RECUS` | `test_le_moteur_reprend_les_secrets_hors_environnement` |
| The module still sees them while it is imported, and the live environment loses them after | `test_les_secrets_sont_presents_pendant_l_import_et_absents_apres` |
| The six keys of the realistic payload are all set, far below the cap | `test_la_charge_reelle_des_six_secrets_tient_sous_le_plafond` |
| A key outside the six is ignored - a pipe cannot rewrite `CONFIG_FILE` | `test_le_point_d_entree_n_accepte_que_les_six_cles` |
| Invalid JSON sets nothing (the test checks one key; the code returns before assigning any) | `test_le_point_d_entree_ignore_un_json_invalide` |
| A terminal is not read (reading it would block) | `test_le_point_d_entree_ignore_un_terminal`, `test_un_descripteur_zero_terminal_n_est_pas_lu` |
| A `--windowed` binary has no `sys.stdin`; the pipe is descriptor 0 | `test_le_binaire_fenetre_lit_le_descripteur_zero_quand_stdin_est_none` |
| Exactly 64 KiB is accepted whole | `test_une_charge_de_exactement_64_kio_est_acceptee` |
| 64 KiB plus one byte is dropped whole | `test_un_octet_de_plus_que_64_kio_perd_le_lot`, `test_un_tube_de_plus_de_64_kio_perd_tout_plutot_que_la_moitie` |
| A value longer than the bound drops the whole batch | `test_une_valeur_trop_longue_perd_le_lot_entier` |
| A value at the bound is accepted, on the longest key name | `test_une_valeur_a_la_borne_est_acceptee` |
| A value carrying a NUL byte drops the whole batch | `test_une_valeur_avec_octet_nul_perd_le_lot_entier` |
| A value that cannot be encoded drops the whole batch | `test_une_valeur_incodable_perd_le_lot_entier` |
| Astral characters count as two units, as Windows counts them | `test_une_valeur_hors_bmp_compte_double` |
| `--verifier-tube` answers 0 or 3, and prints nothing | `test_le_mode_verification_du_tube_rend_un_code` |

## The secret at rest

| Case | Test |
|---|---|
| A tampered encrypted secret is refused | `tests/test_core.py::test_secret_altere_est_refuse` |
| An unreadable secret blob gives an empty store instead of raising | `tests/test_core.py::test_un_secret_illisible_donne_un_dictionnaire_vide` |
| The password never appears in clear **under DPAPI (Windows)** | `tests/test_core.py::test_le_mot_de_passe_n_apparait_pas_en_clair` |
| Without a keyring, the secret stays in the file **in clear** - the Linux fallback, deliberately unfixed: issue #92 | `tests/test_core.py::test_sans_trousseau_le_secret_reste_dans_le_fichier` |
| A keyring that does not answer gives a readable error | `tests/test_trousseau.py::test_un_trousseau_qui_ne_repond_pas_rend_une_erreur_lisible` |
| A clear that fails while leaving the secret behind is signalled | `tests/test_trousseau.py::test_un_clear_en_echec_qui_laisse_le_secret_est_signale` |
| The secret is written under the lock | `tests/test_trousseau.py::test_le_secret_est_chiffre_dans_le_verrou` |

## The configuration

| Case | Test |
|---|---|
| A field outside its range is refused, and the faulty ones are named | `tests/test_config.py::test_validation_signale_les_champs_fautifs`, `test_validation_refuse_une_fenetre_trop_large` |
| An e-mail address carrying a NUL byte is refused where the field is named, not later in `Popen` | `tests/test_config.py::test_une_adresse_avec_un_octet_nul_est_refusee` |
| A key whose shape is wrong is refused (NVD UUID, GitHub token, Ransomware.live) | `tests/test_config.py::test_une_cle_nvd_qui_n_est_pas_un_uuid_est_refusee`, `test_un_jeton_github_qui_n_a_pas_la_forme_est_refuse`, `test_une_cle_ransomware_tronquee_est_refusee` |
| The default settings carry no secret (the schema, not a write) | `tests/test_config.py::test_aucun_secret_dans_les_reglages` |
| A configuration file that has become unreadable falls back to the defaults instead of raising | `tests/test_core.py::test_des_reglages_illisibles_redonnent_les_defauts` |
| A write leaves no temporary residue | `tests/test_config.py::test_ecriture_atomique_sans_residu` |
| A failed write leaves nothing behind | `tests/test_core.py::test_une_ecriture_ratee_ne_laisse_pas_de_provisoire` |
| A key left in clear by an older version is migrated, and a failed migration keeps it | `tests/test_app_smoke.py::test_les_cles_en_clair_de_config_json_migrent_au_demarrage`, `test_une_migration_ratee_laisse_la_cle_dans_config_json` |
| The settings window refuses an invalid configuration before launching a run | `tests/test_app_smoke.py::test_le_panneau_refuse_une_configuration_invalide_avant_de_lancer` |
| A perimeter file that is not an object, or is unreadable, is refused or ignored | `tests/test_perimetre.py::test_un_fichier_qui_n_est_pas_un_objet_est_refuse`, `tests/test_core.py::test_un_perimetre_illisible_donne_un_dictionnaire_vide` |

A deliberate exception, written here so nobody takes it for an oversight: the **engine API keys**
(`nvd_api_key`, `ransomware_api_key`, `github_token`, `vulncheck_api_key`) are kept in clear in `config.json`. They are
not credentials the project owns, the file is user-only, a warning says so when they are saved,
and the startup migration moves them to the secret store when it can. `test_config.py`'s
"no secret in the settings" only proves the **defaults** carry none; the write path is measured by
`tests/test_core.py::test_une_cle_du_moteur_ne_disparait_pas_a_la_sauvegarde`.

## The lock and concurrent runs

| Case | Test |
|---|---|
| A second instance is refused | `tests/test_core.py::test_deuxieme_instance_refusee` |
| The lock is released after use | `tests/test_core.py::test_verrou_libere_apres_usage` |
| A second execution is refused while one runs | `tests/test_runner.py::test_execution_refusee_si_une_autre_tourne` |
| An abandoned lock does not block the next run | `tests/test_historique.py::test_un_verrou_abandonne_ne_bloque_pas` |
| Writing the history waits for the lock instead of losing the entry | `tests/test_historique.py::test_enregistrer_attend_que_le_verrou_se_libere` |
| An engine that cannot be launched is an error of the launch, not of the lock | `tests/test_runner.py::test_un_moteur_absent_n_est_pas_un_verrou_indisponible` |
| A lock whose `__enter__` raises is reported as an unavailable lock, not as a trace | `tests/test_runner.py::test_un_verrou_impossible_ne_remonte_pas` |
| A `Popen` that refuses its arguments (NUL byte) is a launch error too | `tests/test_runner.py::test_un_argument_invalide_pour_popen_est_un_moteur_non_lance` |

## The network and the preflight

| Case | Test |
|---|---|
| No network at all: the runner returns `reseau` and the report is postponed, not lost (the process exits 1, so the task retries) | `tests/test_runner.py::test_execution_reportee_sans_reseau` |
| The preflight writes its verdict and its duration, in both outcomes | `tests/test_runner.py::test_le_prevol_journalise_son_verdict_et_sa_duree`, `tests/test_runner.py::test_execution_reportee_sans_reseau` |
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
| The vendored bytes carry the contracts 1.8.43 depends on (`SECRETS_RECUS`, no redirect, the day marker, `CorpsLu`) | `tests/test_engine_compat.py::test_la_copie_vendorisee_porte_les_contrats_de_1_8_43` |
| The pinned engine actually enables the finite e-mail size cap | `tests/test_audit_2026_12_17.py::test_le_moteur_vendorise_active_le_plafond_email_par_defaut` |

## The daily PDF

| Case | Test |
|---|---|
| A glyph absent from DejaVuSans never becomes an empty square in the PDF | `tests/test_pdf_rapport.py::test_le_texte_du_pdf_remplace_les_emojis_et_drapeaux` |
| Raw Markdown heading markers become styled headings | `tests/test_pdf_rapport.py::test_les_marqueurs_de_titres_deviennent_des_styles` |
| URLs become links without swallowing their punctuation or accepting markup injection | `tests/test_pdf_rapport.py::test_les_url_deviennent_des_liens_sans_avaler_la_ponctuation` |
| An oversized URL is split only at measured, clickable fragments | `tests/test_pdf_rapport.py::test_une_url_trop_longue_est_coupee_en_ancres_qui_tiennent` |
| A bullet and its continuation stay in one block, including across a blank line inside a CVE description | `tests/test_pdf_rapport.py::test_les_lignes_d_un_element_restent_dans_le_meme_bloc`, `tests/test_pdf_rapport.py::test_une_ligne_vide_dans_une_cve_ne_coupe_pas_son_element` |
| The PDF carries real link annotations and section bookmarks | `tests/test_pdf_rapport.py::test_le_pdf_produit_des_liens_et_des_signets` |
| Every page carries its page number | `tests/test_pdf_rapport.py::test_le_pdf_numerote_ses_pages` |
| In PDF mode the e-mail carries the PDF alone, not a second text/HTML copy of the report | `tests/test_pdf_rapport.py::test_en_mode_pdf_le_rapport_n_est_pas_aussi_dans_le_texte_du_courriel` |
| A failed PDF build still sends the original text/HTML message without attachment | `tests/test_pdf_rapport.py::test_un_echec_du_pdf_laisse_partir_le_message_texte` |
| The PDF opens on a compact overview read from the engine header, with its top priorities | `tests/test_synthese_editions.py::test_le_pdf_ouvre_sur_une_synthese_compacte` |

## Multi-format e-mail (Text, HTML, PDF, JPG)

| Case | Test |
|---|---|
| All four formats coexist in one message: two alternative bodies, PDF and numbered JPG attachments | `tests/test_formats_rapport.py::test_les_quatre_formats_coexistent_dans_un_meme_courriel` |
| HTML alone is the clickable rich body, with no plain-text alternative; Text alone is plain only | `tests/test_formats_rapport.py::test_html_seul_garde_le_corps_riche_cliquable_sans_alternative_texte`, `tests/test_formats_rapport.py::test_texte_seul_ne_garde_pas_le_html_et_le_pdf_seul_reste_exclusif` |
| JPG alone automatically adds the clickable HTML body because JPEG carries no links | `tests/test_formats_rapport.py::test_jpg_seul_ajoute_le_html_cliquable_car_une_image_n_a_pas_de_liens` |
| PDF or JPG failure leaves the other selected format(s) intact; PDF alone falls back to original text/HTML | `tests/test_formats_rapport.py::test_un_echec_de_piece_jointe_n_empeche_pas_les_autres_formats`, `tests/test_formats_rapport.py::test_le_pdf_seul_en_echec_restaure_le_message_texte_html_d_origine` |
| The message installer is idempotent | `tests/test_formats_rapport.py::test_installer_est_idempotent_et_suit_les_formats_choisis` |
| JPG pages are valid full-size RGB JPEGs with the report hierarchy; oversize/too-many-page images are refused | `tests/test_jpg_rapport.py::test_le_jpg_produit_des_images_valides_avec_la_hierarchie_du_pdf`, `tests/test_jpg_rapport.py::test_les_garde_fous_de_taille_et_de_pages_empechent_une_piece_geante` |
| JPG page 1 keeps the AT A GLANCE frame with leading diagnostics and has no red accent bars under the title | `tests/test_jpg_rapport.py::test_la_page_1_garde_le_cadre_synthese_et_ne_met_plus_de_barres_rouges` |
| Settings accept all four formats, multiple choices, and still read legacy `texte`/`pdf` values | `tests/test_config.py::test_le_format_du_rapport_accepte_les_quatre_formats`, `tests/test_config.py::test_plusieurs_formats_se_cochent_et_les_anciens_reglages_restent_lisibles` |
| Four checkboxes are shown; unchecking Texte while ticking HTML/PDF/JPG saves the three formats | `tests/test_app_smoke.py::test_la_planification_coche_plusieurs_formats_de_rapport` |
| A list of formats crosses the engine environment without the legacy text ambiguity | `tests/test_runner.py::test_plusieurs_formats_sont_transmis_dans_l_ordre_au_moteur`, `tests/test_runner.py::test_le_texte_seul_reste_distinct_de_l_ancien_texte_plus_html` |

## Stack keyword suggestions

| Case | Test |
|---|---|
| Seven engine defaults are still proposed word for word; aliases, accents, prefixes and ambiguous prefixes behave as documented | `tests/test_suggestions_stack.py::test_les_produits_livres_par_le_moteur_restent_la_reference`, `tests/test_suggestions_stack.py::test_noms_reels_alias_casse_et_accents`, `tests/test_suggestions_stack.py::test_un_prefixe_non_ambigu_propose_deja_la_liste` |
| The 14 vetted listed companies and 21 retained keywords are suggested; the 222 experimental candidates are not injected | `tests/test_suggestions_stack.py::test_la_couche_societes_cotee_est_disponible_pour_la_saisie`, `tests/test_suggestions_pilote.py::test_seuls_les_mots_cles_de_securite_touches_sont_promus_dans_le_catalogue` |
| 54 evidence-backed 2026 terms, 16 strong external terms and 29 retained 2025 terms form the research layer; generic/rejected noise stays out | `tests/test_suggestions_stack.py::test_les_listes_de_recherche_retenues_sont_dans_le_catalogue_sans_bruit`, `tests/test_suggestions_stack.py::test_les_produits_des_recoltes_2025_2026_sont_proposes_avec_leurs_variantes` |
| Already-entered words are not proposed again; a hyphenated spelling stays distinct; unknown distinctive names only yield their normalized form | `tests/test_suggestions_stack.py::test_les_mots_deja_saisis_sont_exclus_sans_modifier_la_graphie_proposee`, `tests/test_suggestions_stack.py::test_les_variantes_avec_et_sans_tiret_restent_distinctes`, `tests/test_suggestions_stack.py::test_un_nom_inconnu_ne_propose_que_sa_forme_normalisee` |
| Suggestion buttons append to the keywords field without saving or replacing custom input, then vanish when already present | `tests/test_app_smoke.py::test_les_suggestions_de_stack_sont_cliquables_sans_remplacer_la_saisie`, `tests/test_app_smoke.py::test_une_suggestion_inconnue_normalisee_est_ajoutee_au_champ` |
| All nine languages carry the suggestion heading | `tests/test_i18n.py::test_toutes_les_langues_ont_les_memes_cles` |

## Editions, compact overview and local preview

| Case | Test |
|---|---|
| The compact overview reads the real header counts and only the first three priorities | `tests/test_synthese_editions.py::test_la_synthese_lit_les_chiffres_et_les_trois_priorites` |
| A missing or truncated header yields no overview, never guessed zeroes | `tests/test_synthese_editions.py::test_une_synthese_absente_ou_tronquee_ne_produit_rien` |
| Overview titles and labels are escaped and a non-http priority link is dropped | `tests/test_synthese_editions.py::test_le_bandeau_html_echappe_tout_et_ne_garde_que_les_liens_http`, `test_un_lien_de_priorite_non_http_est_oublie` |
| The local preview is decorated atomically and keeps its explicit not-sent banner | `tests/test_synthese_editions.py::test_le_decorateur_de_fichier_ecrit_l_apercu_local_atomiquement`, `test_l_apercu_lu_par_le_moteur_est_decore_et_n_envoie_rien` |
| Preview ignores delivery fields but still refuses an unknown timezone | `tests/test_synthese_editions.py::test_la_validation_d_apercu_ignore_les_champs_de_livraison` |
| The command produces a preview with an empty sender address and no password | `tests/test_synthese_editions.py::test_la_ligne_de_commande_genere_un_apercu_sans_adresse_configuree` |
| Invalid, unknown or path-like edition names, bad fields and bad perimeters are refused | `tests/test_synthese_editions.py::test_un_profil_invalide_est_refuse_avant_toute_execution`, `test_un_profil_inconnu_est_nomme` |
| A profile overrides recipient, window, format and title without mutating the base settings | `tests/test_synthese_editions.py::test_un_profil_change_destinataire_fenetre_format_et_titre_sans_muter_la_base` |
| Its own perimeter is written in its state directory, not over the global file | `tests/test_synthese_editions.py::test_un_profil_fournit_son_perimetre_sans_toucher_au_fichier_global` |
| The engine subject prefix keeps the original subject and is not duplicated | `tests/test_synthese_editions.py::test_greffer_ajoute_le_libelle_au_sujet_et_reste_idempotent` |
| An edition run uses its own working state, with explicit perimeter, preview path and label in the child environment only | `tests/test_synthese_editions.py::test_l_environnement_recoit_le_perimetre_l_apercu_et_le_libelle_explicites`, `test_le_lanceur_travaille_dans_l_etat_propre_a_l_edition` |
| The CLI accepts an edition only for report/preview and forwards the effective settings | `tests/test_synthese_editions.py::test_executer_applique_le_profil_et_transmet_son_etat_isole`, `test_une_edition_n_est_pas_acceptee_pour_les_alertes_ou_l_interface` |
| Local erasure removes edition profiles, states and named previews | `tests/test_app_smoke.py::test_effacer_donnees_retire_les_profils_et_etats_d_edition` |

## The published archives

Since 1.8.31 the release workflow opens **all four** archives before publishing
(`.github/workflows/release.yml`, jobs `windows` and `linux`): it requires exactly two archives per
platform, extracts each one, writes a known payload on the binary's standard input -
`--verifier-tube` must answer 0 for the full payload and 3 for a partial one - then runs the
archive's own `--doctor --json` on an empty data directory and hands the report to
`tools/verifier_archive.py`. That tool requires `Moteur` **and** `Moteur importable` to be `ok` -
an archive whose engine verifies but does not import passes the first line and fails the second,
the defect 1.8.30 shipped - and requires an archive named portable to report a portable data
directory. A missing archive, a binary that lost its pipe reading, an engine that does not import,
or a portable archive that does not start in portable mode therefore fails the build rather than
the download.

## The dated archive and the trends view

| Case | Test |
|---|---|
| Seven dates are kept; the older date JSON, HTML and TXT are removed | `tests/test_archive_tendances.py::test_la_retention_ne_garde_que_les_sept_dates_les_plus_recentes` |
| An index entry cannot carry a path, a non-date or a malformed value | `tests/test_archive_tendances.py::test_un_index_abime_ne_produit_pas_de_chemin_hors_archive` |
| A corrupt dated JSON or an empty HTML string is ignored | `tests/test_archive_tendances.py::test_un_json_abime_et_une_page_vide_sont_ignores` |
| HTML pages and text are rebuilt from the JSON without the engine | `tests/test_archive_tendances.py::test_reconstruire_refait_les_pages_depuis_le_json_sans_relancer_le_moteur` |
| The home page has a date picker checked against the date list and a no-JS date list | `tests/test_archive_tendances.py::test_la_page_accueil_offre_le_selecteur_valide_et_la_liste_sans_js` |
| A successful run archives the sent report; a failed one does not | `tests/test_archive_tendances.py::test_un_run_reussi_archive_le_rapport_envoye`, `test_un_run_en_echec_n_archive_pas` |
| The trend series covers the seven full days before today; an empty day stays at 0 | `tests/test_archive_tendances.py::test_la_serie_couvre_les_sept_jours_complets_avant_aujourd_hui` |
| Without a stats base or history the view returns None instead of raising | `tests/test_archive_tendances.py::test_tendances_sans_base_ou_sans_donnees_ne_levent_pas` |
| The panel exposes the Archive and Trends buttons; both no-op cleanly without data | `tests/test_app_smoke.py::test_le_panneau_offre_l_archive_et_les_tendances`, `test_ouvrir_archive_et_tendances_sans_donnees_ne_leve_pas` |

## Not covered, and why

- **A longer stream whose first 64 KiB form a complete document is read whole.** The cap bounds
  the read, not the payload; the parent writes one document and closes. Named in the comment above
  `TAILLE_MAX_TUBE`, in `src/secdailybrief/__main__.py`. No issue: assumed.
- **What the Linux plaintext fallback tells the user** is decided (issue #92, closed): the
  diagnostic reports it as an *avertissement* and `docs/PROTECTION.md` names the three storage
  cases. No test asserts what the *window* displays - the doctor's status is what is frozen.
- **A false negative in the network preflight** is measured (10 December 2026, recorded in the
  handover) rather than tested: the probe is a real network call, and issue #93, closed, accepted
  the two-hour retry window as the mitigation.
- **The graphical interface** is covered by smoke tests (`tests/test_app_smoke.py`) but not by a
  real window on a real desktop, nor by screenshots. No issue: assumed.
- **An IDN webhook host in Unicode** (`http://hé.example`) is refused: the host rule accepts DNS
  labels in ASCII. Its punycode form (`http://xn--…`) is accepted and is the documented
  workaround. Frozen by `test_un_hote_unicode_est_refuse_le_punycode_passe` and by the
  compatibility test, which reads the vendored engine. No issue: fail closed, with a workaround.
