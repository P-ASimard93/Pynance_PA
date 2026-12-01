import math
import customtkinter as ctk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np

class GovernmentView(ctk.CTkFrame):
    # construit l'interface
    def __init__(self, master, controller, engine):
        super().__init__(master, fg_color = "#0b0e11")
        self.controller = controller
        self.engine = engine

        self.grid_columnconfigure(0, weight = 1)
        self.grid_rowconfigure(3, weight =1)

        header = ctk.CTkFrame(self, fg_color = "#181a20", corner_radius = 8)
        header.grid(row = 0, column = 0, padx = 18, pady = (18,10), sticky = "ew")

        ctk.CTkLabel(header, text = "GOUVERNEMENT", text_color = "#0ecb81", 
                     font = ("Arial", 12, "bold")).pack(anchor = "w", padx = 18, 
                                                        pady = (12,2))

        ctk.CTkLabel(header, text = "Situation fiscale", text_color = "#eaecef", 
                     font = ("Arial", 24, "bold")).pack(anchor = "w", padx = 18, 
                                                        pady = (0,12))

        self.tabs = ctk.CTkTabview(self)
        self.tabs.grid(row = 1, column = 0, padx = 18, pady = 10, sticky = "nsew")
        self.grid_rowconfigure(1, weight = 1)

        self.tax_tab = self.tabs.add("Taxes / argent")
        self.politics_tab = self.tabs.add("Corruption / politique")

        self.risk_labels = []
        self.risk_status_labels = []

        self.country_label = ctk.CTkLabel( self.tax_tab, text = "", text_color = "#eaecef", 
                                          font = ("Arial", 16, "bold"))
        self.country_label.pack(anchor = "w", padx = 16, pady = (12, 8))

        self.fiscal_stats_label = ctk.CTkLabel(self.tax_tab, text = "", text_color = "#848e9c", justify = "left")
        self.fiscal_stats_label.pack(anchor = "w", padx = 16, pady = (0, 8))

        immigration_row = ctk.CTkFrame(self.tax_tab, fg_color = "transparent")
        immigration_row.pack(anchor = "w", padx = 16, pady = (0, 8))

        ctk.CTkButton(immigration_row, text = "Immigrer dans un pays plus prospère", command = self.immigrate).pack(side = "left", padx = (0, 10))

        self.immigrate_status = ctk.CTkLabel(immigration_row, text = "", text_color = "#848e9c")
        self.immigrate_status.pack(side = "left")

        self.pending_immigration_from = None

        self.tax_havens_label = ctk.CTkLabel(self.tax_tab, text="", text_color="#848e9c", 
                                             wraplength=900)
        self.tax_havens_label.pack(anchor = "w", padx = 16, pady = 4)

        self.offshore_country_menu = ctk.CTkComboBox(self.tax_tab, values = self.engine.government.tax_haven_countries, 
                                                     command = lambda _: self.refresh())
        self.offshore_country_menu.pack(anchor = "w", padx = 16, pady = 4)

        self.offshore_balance_label = ctk.CTkLabel(self.tax_tab, text="Solde cachée : 0,00 $", 
                                                   text_color="#eaecef")
        self.offshore_balance_label.pack(anchor = "w", padx = 16, pady = 4)

        self.offshore_entry = ctk.CTkEntry(self.tax_tab, placeholder_text="Montant à transférer")
        self.offshore_entry.pack(fill = "x", padx = 16, pady = 8)

        offshore_buttons = ctk.CTkFrame(self.tax_tab, fg_color = "transparent")
        offshore_buttons.pack(anchor = "w", padx = 16, pady = 4)

        ctk.CTkButton(offshore_buttons, text = "Déposer", command = lambda: self.transfer_offshore("deposit_offshore")).pack(side = "left", padx = (0, 8))

        ctk.CTkButton(offshore_buttons, text = "Retirer", command = lambda: self.transfer_offshore("withdraw_offshore")).pack(side = "left")

        self.offshore_status = ctk.CTkLabel(self.tax_tab, text = "", text_color = "#848e9c")
        self.offshore_status.pack(anchor = "w", padx = 16, pady = 4)

        self.add_risk_section(self.tax_tab)

        self.figure, self.axis = plt.subplots(figsize = (8, 4), facecolor = "#181a20")
        self.axis.set_facecolor("#181a20")
        self.axis.tick_params(colors = "#eaecef")
        for spine in self.axis.spines.values():
            spine.set_color("#363c4e")
        self.axis.set_ylim(0, 100)
        self.axis.set_xlabel("Temps (1 point = 10 itérations)", color = "#eaecef")
        self.axis.set_ylabel("Santé fiscale", color = "#eaecef")
        self.axis.grid(True, color = "#363c4e", alpha = 0.5)
        (self.fiscal_line,) = self.axis.plot([], [], color = "#0ecb81", linewidth = 2)
        self.canvas = FigureCanvasTkAgg(self.figure, master = self.tax_tab)
        self.canvas.get_tk_widget().pack(fill = "both", expand = True, padx = 16, 
                                         pady = (8,16))
        self.last_plot_data = None
        self.last_plot_country = None
        self.last_tax_havens = None
        self.last_is_president = None
        self.cached_texts = {}

        self.influence_label = ctk.CTkLabel(
            self.politics_tab, text = "", text_color = "#eaecef", font = ("Arial", 14, "bold"))
        self.influence_label.pack(anchor = "w", padx = 16, pady = (12, 4))

        self.election_label = ctk.CTkLabel(self.politics_tab, text = "", 
                                           text_color = "#eaecef")
        self.election_label.pack(anchor = "w", padx = 16, pady = 4)

        self.add_risk_section(self.politics_tab)

        self.non_president_panel = ctk.CTkFrame(self.politics_tab, fg_color = "#181a20", corner_radius = 8)
        self.non_president_panel.pack(fill="x", padx=16, pady=8)

        ctk.CTkLabel(self.non_president_panel, text = "Actions de corruption -- non-président", 
                     text_color = "#eaecef", font = ("Arial", 14, "bold")).pack(anchor = "w", padx = 16, pady = (12, 4))

        ctk.CTkLabel(self.non_president_panel, text = "Coût : 10 000$ par point d'influence", 
                     text_color = "#848e9c").pack(anchor = "w", padx = 12, pady = 4)

        self.bribe_entry = ctk.CTkEntry(self.non_president_panel, placeholder_text = "Nombre de pots-de-vin")
        self.bribe_entry.pack(fill = "x", padx = 12, pady = 4)

        ctk.CTkButton(self.non_president_panel, text = "Payer un pot-de-vin", 
                      command = self.submit_bribe).pack(anchor = "w", padx = 12, pady = 4)

        ctk.CTkButton(self.non_president_panel, text = "Soudoyer le stagiaire de le banque (+15 crédit) -- 25 000$", 
                      command = self.submit_credit_bribe).pack(anchor = "w", padx = 12, pady = 4)

        self.bribe_status = ctk.CTkLabel(self.non_president_panel, text = "", 
                                         text_color = "#848e9c")
        self.bribe_status.pack(anchor = "w", padx = 12, pady = (4, 12))

        self.president_panel = ctk.CTkFrame(self.politics_tab, fg_color = "#181a20", 
                                            corner_radius = 8)
        ctk.CTkLabel(self.president_panel, text = "Actions de corruption -- président", 
                     text_color = "#eaecef").pack(anchor = "w", padx = 12, pady = (12, 4))

        ctk.CTkButton(self.president_panel, text = "Imprimer de l'argent portant ton visage (+150 000$, -15 santé) -- 40 influence", 
                      command = self.print_presidential_money).pack(anchor = "w", padx = 12, pady = 4)

        ctk.CTkButton(self.president_panel, text = "Faire grimper la valeur de la banque de 10% -- 35 influence", 
                              command = self.boost_bank_value).pack(anchor = "w", padx = 12, pady = 4)

        self.president_action_status = ctk.CTkLabel(self.president_panel, 
                                                    text = "", text_color = "#848e9c")
        self.president_action_status.pack(anchor = "w", padx = 12, pady = (4, 12))

        self.refresh()

    # modifie le texte d'un widget seulement si son contenu a changé
    def set_text_if_changed(self, key, widget, text):
        if self.cached_texts.get(key) != text:
            self.cached_texts[key] = text
            widget.configure(text = text)

    # actualise les statistiques, les informations du joueur ainsi que
    # le graphique
    def refresh(self):
        state = self.engine.database.get("government_state")
        if not isinstance(state, dict):
            state = {}

        players = state.get("players", {})
        fiscal_health = state.get("fiscal_health", {})
        fiscal_history = state.get("fiscal_history", {})

        # ignore les valeurs invalides ainsi que les booléens avant de calculer
        # les stats Numpy
        fiscal_values = [value for value in fiscal_health.values() if isinstance(value, (int, float)) and not isinstance(value, bool) 
                         and math.isfinite(value)]

        if fiscal_values:
            values = np.asarray(fiscal_values, dtype = float)

            stats_text = (f"Tous les pays - moyenne: {np.mean(values):.1f} / 100 | médiane: {np.median(values):.1f} | écart-type: {np.std(values):.1f} | min: {np.min(values):.1f} | max: {np.max(values):.1f}")
        else:
            stats_text = "Statistiques fiscales indisponibles."

        self.set_text_if_changed("fiscal_stats", self.fiscal_stats_label, stats_text)

        player_state = players.get(self.engine.username, {})

        if not isinstance(player_state, dict):
            player_state = {}

        country = (player_state.get("country") if isinstance(player_state, dict)
                    else None)

        # le client détecte la réussite lorsque le pays reçu par synchronisation change
        if (self.pending_immigration_from is not None and country is not None and country != self.pending_immigration_from):
            self.immigrate_status.configure(text = f"Immigration réussie: {self.pending_immigration_from} -> {country}")
            self.pending_immigration_from = None

        tax_havens = state.get("tax_haven_countries", [])

        if not isinstance(tax_havens, list):
            tax_havens = []

        havens_tuple = tuple(tax_havens)

        if havens_tuple != self.last_tax_havens:
            self.last_tax_havens = havens_tuple
            self.offshore_country_menu.configure(values = tax_havens)
            offshore_rate = self.engine.government.offshore_tax_rate
            self.set_text_if_changed("tax_havens", self.tax_havens_label, f"Paradis fiscaux ({offshore_rate:.1%} par prèlevement) : {', '.join(tax_havens)}")

        selected_country = self.offshore_country_menu.get()

        if selected_country not in tax_havens:
            selected_country = tax_havens[0] if tax_havens else ""
            self.offshore_country_menu.set(selected_country)

        accounts = player_state.get("offshore_accounts", {})
        balance = accounts.get(selected_country, 0.0) if isinstance(accounts, dict) else 0.0
        self.set_text_if_changed("balance", self.offshore_balance_label, f"Solde cachée -- {selected_country} : {balance:,.2f}")

        influence = player_state.get("political_influence", 0.0)
        self.set_text_if_changed("influence", self.influence_label, f"Influence politique : {influence:.1f} / 100")

        risk = player_state.get("risk", 0.0)
        risk_text = f"Risque de détection: {risk:.1f} / 100"

        if self.cached_texts.get("risk") != risk_text:
            self.cached_texts["risk"] = risk_text

            for label in self.risk_labels:
                label.configure(text = risk_text)

        government = self.engine.government

        health = fiscal_health.get(country) if country else None

        if (isinstance(health, bool) or not isinstance(health, (int, float)) or not math.isfinite(health)):
            country_text = "Aucune donnée gouvernementale disponible."
        else:
            tax_rate = (government.tax_rate_zero_health + (government.tax_rate_full_health - government.tax_rate_zero_health) * (health / 100.0))
            country_text = (f"Pays : {country} --- Santé fiscale : {health:.1f} / 100 --- Taux de taxe : {tax_rate:.1%}")

        self.set_text_if_changed("country", self.country_label, country_text)

        history = fiscal_history.get(country, []) if country else []
        valid_history = [value for value in history if isinstance(value, (int,float)) 
                         and not isinstance(value,bool) and math.isfinite(value)]

        plot_data = (country, tuple(valid_history))

        if plot_data != self.last_plot_data:
            self.last_plot_data = plot_data

            if valid_history:
                self.fiscal_line.set_data(range(len(valid_history)), valid_history)
            else:
                self.fiscal_line.set_data([],[])

            self.axis.set_xlim(0, max(1, len(valid_history) - 1))

            if country != self.last_plot_country:
                self.last_plot_country = country
                self.axis.set_title(f"Évolution de la santé fiscale - {country or 'pays inconnu'}", 
                                    color = "#eaecef")

            self.canvas.draw_idle()

        is_president = bool(player_state.get("is_president", False))
        if is_president:
            self.set_text_if_changed("election", self.election_label, f"Président de {country}")
        else:
            interval = government.election_interval
            remaining = interval - (self.engine.iteration % interval)
            self.set_text_if_changed("election", self.election_label, f"Pas président -- prochaine élection dans {remaining} ticks")

        if is_president != self.last_is_president:
            self.last_is_president = is_president
            if is_president:
                self.non_president_panel.pack_forget()
                self.president_panel.pack(fill = "x", padx = 16, pady = 8)
            else:
                self.president_panel.pack_forget()
                self.non_president_panel.pack(fill = "x", padx = 16, pady = 8)

    # valide le nombre de pots-de-vin et en fait la demande au moteur logique
    def submit_bribe(self):
        try:
            count = int(self.bribe_entry.get())
        except ValueError:
            self.bribe_status.configure(text = "Entre un nombre entier de pots-de-vin.")
            return

        if count <= 0:
            self.bribe_status.configure(text = "Le nombre de pots-de-vin doit être positif.")
            return

        accepted = self.engine.request_bank_action("bribe", count)

        if not accepted:
            self.bribe_status.configure(text = "Demande refusée: vérifie ton solde et ton plafond d'influence")
            return

        if self.engine.hosting:
            self.bribe_status.configure(text = "Pot-de-vin payé.")
            self.bribe_entry.delete(0, "end")
            self. refresh()
        else:
            self.bribe_status.configure(text = "Demande envoyée à l'hôte.")

    # demande au moteur logique d'exécuter l'action de corruption de cote 
    # de crédit
    def submit_credit_bribe(self):
        accepted = self.engine.request_bank_action("bribe_credit")

        if not accepted:
            self.bribe_status.configure(text = "Demande refusée: vérifie ton solde (doit être plus grand que 25 000$) et que ta cote de crédit est en dessous de 100.")
            return

        if self.engine.hosting:
            self.bribe_status.configure(text = "Le stagiaire a 'accidentellement' changé ton dossier (+15 cote de crédit)")
            self.refresh()
        else:
            self.bribe_status.configure(text = "Demande envoyée à l'hôte")

    # demande au moteur logique la réduction du facteur de risque et affiche
    # le résultat
    def cover_traces(self):
        accepted = self.engine.request_bank_action("cover_traces")

        if not accepted:
            message = "Couverture refusée : vérifie ton solde et ton risque."
        elif self.engine.hosting:
            message = "Traces couvertes."
            self.refresh()
        else:
            message = "Demande envoyée à l'hôte."

        for label in self.risk_status_labels:
            label.configure(text = message)

    # valide un dépôt / un retrait d'argent dans un paradis fiscal et en fait
    # la demande au moteur logique
    def transfer_offshore(self, action):
        try:
            amount = float(self.offshore_entry.get())
        except ValueError:
            self.offshore_status.configure(text = "Entre un montant valide")
            return

        if not math.isfinite(amount) or amount <= 0:
            self.offshore_status.configure(text = "Le montant doit être positif.")
            return

        country = self.offshore_country_menu.get()
        if not country:
            self.offshore_status.configure(text = "Sélectionne un paradis fiscal.")
            return

        accepted = self.engine.request_bank_action(action, {"country": country, "amount": amount})

        if not accepted:
            self.offshore_status.configure(text = "Transfert refusé : vérifie ton solde.")
        elif self.engine.hosting:
            label = "Dépôt effectué." if action == "deposit_offshore" else "Retrait effectué."
            self.offshore_status.configure(text = label)
            self.offshore_entry.delete(0, "end")
            self.refresh()
        else:
            self.offshore_status.configure(text = "Demande envoyée à l'hôte")

    # ajoute à l'interface le bouton de couverture risque ainsi que les informations
    # sur le risque
    def add_risk_section(self, parent):
        panel = ctk.CTkFrame(parent, fg_color = "#181a20", corner_radius = 8)
        panel.pack(fill = "x", padx = 16, pady = 8)

        risk_label = ctk.CTkLabel(panel, text = "Risque de détection : 0/100", 
                                  text_color = "#eaecef")
        risk_label.pack(anchor = "w", padx = 12, pady = (8,4))
        self.risk_labels.append(risk_label)

        ctk.CTkButton(panel, text = "Couvrir mes traces -- 100 000$", command = self.cover_traces).pack(anchor = "w", padx = 12, pady = 4)

        status_label = ctk.CTkLabel(panel, text = "", text_color = "#848e9c")
        status_label.pack(anchor = "w", padx = 12, pady = (4, 8))
        self.risk_status_labels.append(status_label)

    # demande au moteur logique d'exécuter l'action présidentielle qui augmente
    # la valeur de la banque
    def boost_bank_value(self):
        accepted = self.engine.request_bank_action("presidential_bank_boost")

        if not accepted:
            self.president_action_status.configure(text = "Action refusée : il faut être président et avoir 35 points d'influence.")
        elif self.engine.hosting:
            self.president_action_status.configure(text = "La valeur de la banque a augmenté de 10%.")
            self.refresh()
        else:
            self.president_action_status.configure(text = "Demande envoyée à l'hôte.")

    # demande au moteur logique d'imprimer de l'argent (action présidentielle)
    def print_presidential_money(self):
        accepted = self.engine.request_bank_action("presidential_money_printer")

        if not accepted:
            self.president_action_status.configure(text = "Action refusée: il faut être président et avoir 40 points d'influence")
        elif self.engine.hosting:
            self.president_action_status.configure(text = "Billets imprimés! +150 000$, mais la santé fiscale du pays chute de 15 points.")
            self.refresh()
        else:
            self.president_action_status.configure(text = "Demande envoyée à l'hôte.")

    # demande au moteur logique d'effectuer l'action d'immigration et affiche
    # la confirmation une fois que le changement de pays est confirmé 
    def immigrate(self):
        previous_country = self.last_plot_country
        accepted = self.engine.request_bank_action("immigrate")

        if not accepted:
            self.immigrate_status.configure(text = "Immigration impossible: aucun pays éligible n'a une meilleure santé fiscale.")
            return

        if self.engine.hosting:
            self.refresh()
            new_country = self.last_plot_country or "un nouveau pays"
            if previous_country and new_country != previous_country:
                self.immigrate_status.configure(text = f"Immigration réussie : {previous_country} -> {new_country}")
            else:
                self.immigrate_status.configure(text = f"Immigration réussie vers {new_country}")
        else:
            self.pending_immigration_from = previous_country
            self.immigrate_status.configure(text = "Demande d'immigration envoyée à l'hôte")