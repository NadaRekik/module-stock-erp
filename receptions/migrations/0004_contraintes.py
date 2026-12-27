from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("receptions", "0003_remplir_champs_unicite"),
    ]

    operations = [
        migrations.AddConstraint(
            model_name="derogationcapacite",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("statut__in", ["EN_ATTENTE", "ACCORDEE", "REFUSEE"])
                ),
                name="derogation_statut_valide",
            ),
        ),
        migrations.AddConstraint(
            model_name="derogationcapacite",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(
                        ("date_decision__isnull", True),
                        ("decideur__isnull", True),
                        ("ligne_en_attente__isnull", False),
                        ("statut", "EN_ATTENTE"),
                    ),
                    models.Q(
                        models.Q(("statut", "EN_ATTENTE"), _negated=True),
                        ("date_decision__isnull", False),
                        ("decideur__isnull", False),
                        ("ligne_en_attente__isnull", True),
                    ),
                    _connector="OR",
                ),
                name="derogation_decision_coherente",
            ),
        ),
        migrations.AddConstraint(
            model_name="emplacement",
            constraint=models.CheckConstraint(
                condition=models.Q(("code", ""), _negated=True),
                name="emplacement_code_non_vide",
            ),
        ),
        migrations.AddConstraint(
            model_name="emplacement",
            constraint=models.CheckConstraint(
                condition=models.Q(("capacite__gte", 0)),
                name="emplacement_capacite_positive",
            ),
        ),
        migrations.AddConstraint(
            model_name="lignereception",
            constraint=models.CheckConstraint(
                condition=models.Q(("quantite_commandee__gt", 0)),
                name="ligne_commandee_positive",
            ),
        ),
        migrations.AddConstraint(
            model_name="lignereception",
            constraint=models.CheckConstraint(
                condition=models.Q(("quantite_annoncee__gte", 0)),
                name="ligne_annoncee_positive",
            ),
        ),
        migrations.AddConstraint(
            model_name="lignereception",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("quantite_recue__isnull", True),
                    ("quantite_recue__gte", 0),
                    _connector="OR",
                ),
                name="ligne_recue_positive",
            ),
        ),
        migrations.AddConstraint(
            model_name="lignereception",
            constraint=models.CheckConstraint(
                condition=models.Q(("etat__in", ["BON", "ABIME"])),
                name="ligne_etat_valide",
            ),
        ),
        migrations.AddConstraint(
            model_name="mouvementstock",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("type_mouvement", "ENTREE"),
                    models.Q(
                        ("emplacement__isnull", False), ("type_mouvement", "RANGEMENT")
                    ),
                    _connector="OR",
                ),
                name="mouvement_type_valide",
            ),
        ),
        migrations.AddConstraint(
            model_name="notification",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("destinataire__in", ["FOURNISSEUR", "COMPTABILITE"])
                ),
                name="notification_destinataire_valide",
            ),
        ),
        migrations.AddConstraint(
            model_name="reception",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    (
                        "statut__in",
                        [
                            "A_COMPTER",
                            "A_CONTROLER",
                            "NON_CONFORME",
                            "ECART_NOTIFIE",
                            "A_LOTIR",
                            "RECUE",
                            "RANGEE",
                        ],
                    )
                ),
                name="reception_statut_valide",
            ),
        ),
        migrations.AddConstraint(
            model_name="reception",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(
                        ("date_reception__isnull", False),
                        ("numero_bon__isnull", False),
                        ("statut__in", ["RECUE", "RANGEE"]),
                    ),
                    models.Q(
                        models.Q(("statut__in", ["RECUE", "RANGEE"]), _negated=True),
                        ("date_reception__isnull", True),
                        ("numero_bon__isnull", True),
                    ),
                    _connector="OR",
                ),
                name="reception_bon_si_recue",
            ),
        ),
        migrations.AddConstraint(
            model_name="stockemplacement",
            constraint=models.UniqueConstraint(
                fields=("emplacement", "article", "cle_lot"),
                name="stock_emplacement_unique",
            ),
        ),
        migrations.AddConstraint(
            model_name="stockemplacement",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(("cle_lot", 0), ("lot__isnull", True)),
                    models.Q(("cle_lot", models.F("lot")), ("lot__isnull", False)),
                    _connector="OR",
                ),
                name="stock_emplacement_cle_lot",
            ),
        ),
        migrations.AddConstraint(
            model_name="stockemplacement",
            constraint=models.CheckConstraint(
                condition=models.Q(("quantite__gte", 0)),
                name="stock_emplacement_positif",
            ),
        ),
    ]
