import csv
import json
import math
import random
from pathlib import Path

class Government:
    tax_interval = 150
    initial_fiscal_health = 50.0
    tax_rate_zero_health = 0.30
    tax_rate_full_health = 0.10
    fiscal_history_limit = 200
    bribe_cost_per_influence = 10000.0
    max_political_influence = 100.0
    bribe_risk_per_10k = 5.0
    risk_growth_per_check = 0.1
    cover_traces_cost = 100000.0
    cover_traces_reduction = 10.0
    tax_haven_count = 5
    offshore_tax_rate = 0.075
    election_interval = 600
    presidential_bank_boost_influence_cost = 35.0
    presidential_bank_boost_rate = 0.10
    presidential_bank_boost_risk = 5.0
    risk_check_interval = 20
    credit_bribe_cost = 25000.0
    credit_bribe_gain = 15
    credit_bribe_risk = 8.0
    money_printer_influence_cost = 40.0
    money_printer_payout = 150000.0
    money_printer_health_penalty = 15.0
    money_printer_risk = 12.0

    # initialise les données des pays, la santé fiscale et les comptes du gouvernement
    def __init__(self, reset_state = True):
        self.data_directory = Path(__file__).resolve().parent
        self.country_file = (self.data_directory.parent / "random_events" / "country-list.csv")
        self.state_file = self.data_directory / "government_state.json"
        self.players = {}

        with self.country_file.open("r", encoding = "utf-8", newline = "") as file:
            rows = csv.DictReader(file)
            self.countries = list(dict.fromkeys(row["country"].strip() 
                                                for row in rows if row.get("country") 
                                                and row["country"].strip()))

            if not self.countries:
                raise ValueError(f"Aucun pays trouvé dans {self.country_file}")

            if len(self.countries) <= self.tax_haven_count:
                raise ValueError("Il faut plus de pays que le nombre de paradis fiscaux.")

            self.tax_haven_countries = random.sample(self.countries, self.tax_haven_count)

            self.country_set = set(self.countries)
            self.tax_haven_set = set(self.tax_haven_countries)

            self.fiscal_health = {country: self.initial_fiscal_health for country 
                                  in self.countries}

            self.fiscal_history = {country: [health] for country, health in self.fiscal_health.items()}

            self.regions_file = (self.data_directory.parent / "random_events" / "countries_regions.json")

            with self.regions_file.open("r", encoding = "utf-8") as file:
                countries_by_region = json.load(file)

            if not isinstance(countries_by_region, dict):
                raise ValueError(f"Format invalide : {self.regions_file}")

            self.countries_by_region = {region: [country for country in countries if country in self.fiscal_health] 
                                        for region, countries in countries_by_region.items()}

            if not reset_state and self.state_file.exists():
                self.load_state()

    # crée les données gouvernementales d'un joueur qui n'est pas encore enregistré.
    def add_player(self, player_id, save = True):
        if player_id in self.players:
            return

        available_countries = [country for country in self.country_set if country not in self.tax_haven_set]

        self.players[player_id] = {"country": random.choice(available_countries),
                                   "offshore_accounts": {},
                                   "offshore_deposit_counts": {}, 
                                   "political_influence": 0.0,
                                   "risk": 0.0,
                                   "is_president": False}
        if save:
            self.save_state()

    # calcule le taux d'imposition du pays d'après sa santé fiscale
    def get_tax_rate(self,country):
        if country not in self.fiscal_health:
            raise KeyError(f"Pays inconnu: {country!r}")

        health_ratio = self.fiscal_health[country] / 100
        return (self.tax_rate_zero_health + (self.tax_rate_full_health - self.tax_rate_zero_health) 
                * health_ratio)
    
    # charge le "government_state" sauvegardé et valide les données sauvegardées 
    def load_state(self):
        with self.state_file.open("r", encoding = "utf-8") as file:
            state = json.load(file)

        if not isinstance(state, dict) or not isinstance(state.get("players"), dict):
            raise ValueError(f"État gouvernemental invalide: {self.state_file}")

        saved_havens = state.get("tax_haven_countries")
                
        if saved_havens is None:
            occupied_countries = {player.get("country") for player in state["players"].values() 
                                if isinstance(player,dict) and player.get("country") in self.country_set}
            available_havens = [country for country in self.country_set if country not in occupied_countries]
            if len(available_havens) < self.tax_haven_count:
                raise ValueError("Impossible de choisir les paradis fiscaux")
                
            saved_havens = random.sample(available_havens, self.tax_haven_count)
                
        if ( not isinstance(saved_havens, list) or len(saved_havens) != self.tax_haven_count 
            or any(country not in self.country_set for country in saved_havens) 
            or len(set(saved_havens)) != self.tax_haven_count):
            raise ValueError("Liste de paradis fiscaux invalide.")
                
        self.tax_haven_countries = saved_havens
        self.tax_haven_set = set(self.tax_haven_countries)

        for player_id, player_state in state["players"].items():   
            if (not isinstance(player_state, dict) or player_state.get("country") not in self.country_set):
                raise ValueError(f"Pays invalide dans l'état gouvernemental pour {player_id!r}")

            influence = player_state.get("political_influence", 0.0)

            if( isinstance(influence,bool) or not isinstance(influence, (int, float)) 
            or not math.isfinite(influence) or not 0 <= influence <= self.max_political_influence):
                raise ValueError(f"Influence politique invalide pour {player_id!r}")

            player_state["political_influence"] = float(influence)

            risk = player_state.get("risk", 0.0)

            if (isinstance(risk,bool) or not isinstance(risk, (int, float)) 
                or not math.isfinite(risk) or not 0 <= risk <= 100):
                raise ValueError(f"Risque de corruption invalide pour {player_id!r}")

            player_state["risk"] = float(risk)

            accounts = player_state.get("offshore_accounts", {})

            if (not isinstance(accounts, dict) or any(country not in self.tax_haven_set for country in accounts)):
                raise ValueError(f"Comptes cachés invalides pour {player_id!r}")

            for country, balance in accounts.items():
                if(isinstance(balance, bool) or not isinstance(balance, (int, float)) or not math.isfinite(balance) or balance < 0):
                    raise ValueError(f"Solde cachée invalide pour {player_id!r}")
                accounts[country] = float(balance)

            player_state["offshore_accounts"] = accounts

            deposit_counts = player_state.get("offshore_deposit_counts", {})
            if (not isinstance(deposit_counts, dict) or any(country not in self.tax_haven_set for country in deposit_counts) 
                or any (isinstance(count, bool) or not isinstance(count, int) or count < 0 for count in deposit_counts.values())):
                raise ValueError(f"Historique de dépôts cachés invalide pour {player_id!r}")

            player_state["offshore_deposit_counts"] = deposit_counts

            is_president = player_state.get("is_president", False)
            if not isinstance(is_president, bool):
                raise ValueError(f"Statut présidentiel invalide pour {player_id!r}")

            player_state["is_president"] = is_president

            if(not isinstance(player_state, dict) or player_state.get("country") 
               not in self.country_set or player_state.get("country") in self.tax_haven_set):
                raise ValueError(f"Pays invalide dans l'état gouvernemental pour {player_id!r}")
                
        saved_health = state.get("fiscal_health", {})
        if not isinstance(saved_health, dict):
            raise ValueError(f"Santé fiscale invalide: {self.state_file}")

        for country,health in saved_health.items():
            if(country not in self.fiscal_health or isinstance(health,bool) 
               or not isinstance(health, (int, float)) or not math.isfinite(health) 
               or not 0 <= health <= 100):
                raise ValueError(f"Santé fiscale invalide pour {country!r}")
            
            self.fiscal_health[country] = float(health)

        saved_history = state.get("fiscal_history", {})

        if not isinstance(saved_history, dict):
            raise ValueError("Historique fiscal invalide")

        for country in self.countries:
            values = saved_history.get(country)

            if values is None:
                self.fiscal_history[country] = [self.fiscal_health[country]]
                continue

            if not isinstance(values, list):
                raise ValueError(f"Historique fiscal invalide pour {country!r}")

            valid_values = []
            for value in values:
                if (isinstance(value,bool) or not isinstance(value, (int, float)) 
                    or not math.isfinite(value) 
                    or not 0 <= value <= 100):
                    raise ValueError(f"Valeur d'historique invalide pour {country!r}")
                valid_values.append(float(value))

            self.fiscal_history[country] = (valid_values[-self.fiscal_history_limit:] 
                                            or [self.fiscal_health[country]])

        self.players = state["players"]

    # enregistre les joueurs, la santé, l'historique de santé fiscale ainsi
    # que les paradis fiscaux dans "government_state"
    def save_state(self):
        with self.state_file.open("w", encoding = "utf-8") as file:
            json.dump({"players": self.players, 
                       "fiscal_health": self.fiscal_health, 
                       "fiscal_history": self.fiscal_history,
                       "tax_haven_countries": self.tax_haven_countries}, 
                       file, ensure_ascii = False, separators = (",", ":"))

    # limite la valeur de santé aux bornes définies
    def adjust_health(self, value, minimum = 0.00, maximum = 100.0):
        return max(minimum, min(maximum, value))

    # fait varier la santé fiscale d'un pays d'une valeur aléatoire 
    # située dans une limite et met son historique à jour
    def random_fiscal_drift(self):
        for country, health in self.fiscal_health.items():
            direction = random.choice((-1, 0 ,1))
            if direction != 0:
                health = max(0.0, min(100.0, health + direction * random.uniform(1, 10)))

            self.fiscal_health[country] = health

            history = self.fiscal_history.setdefault(country, [])
            history.append(health)
            if len(history) > self.fiscal_history_limit:
                del history[:-self.fiscal_history_limit]

    # applique l'impact d'un événement global aux pays / à la région concernée
    def apply_global_event_impact(self, event):
        if not event or event.get("scope") != "global":
            return

        impact = event.get("impact", 0.0)
        if (isinstance(impact, bool) or not isinstance(impact, (int, float)) 
            or not math.isfinite(impact)):
            raise ValueError(f"Impact d'événement invalide : {impact!r}")

        variables = event.get("variables", {})
        if not isinstance(variables, dict):
            raise ValueError("Variables d'événement invalides")

        country = variables.get("country")
        region = variables.get("region")

        if country in self.fiscal_health:
            affected_countries = [country]
        elif region in self.countries_by_region:
            affected_countries = self.countries_by_region[region]
        else: 
            affected_countries = []

        # convertit l'impact de l'événement en santé fiscale
        fiscal_change = impact * 12.0

        for affected_country in set(affected_countries):
            self.fiscal_health[affected_country] = self.adjust_health(self.fiscal_health[affected_country] + fiscal_change)

        self.record_fiscal_history()

    # ajoute la santé fiscale actuelle de chaque pays à son historique 
    # tout en appliquant une limite d'historique
    def record_fiscal_history(self):
        for country, health in self.fiscal_health.items():
            history = self.fiscal_history.setdefault(country, [])
            history.append(health)
            del history[:-self.fiscal_history_limit]

    # transforme un montant de pot-de-vin en influence politique et change
    # adéquatement le facteur de risque
    def apply_bribe(self, player_id, amount):
        player_state = self.players.get(player_id)
        if player_state is None:
            return False

        influence = player_state.get("political_influence")
        if (isinstance(amount,bool) or not isinstance(amount, (int, float)) 
            or not math.isfinite(amount) or amount <= 0 or isinstance(influence,bool) 
            or not isinstance(influence, (int, float)) or not math.isfinite(influence) 
            or influence < 0 or influence > self.max_political_influence):
            return False

        influence_gain = amount / self.bribe_cost_per_influence
        if influence + influence_gain > self.max_political_influence:
            return False

        # le risque augmente proportionnellement avec points d'influence obtenus
        risk_gain = amount / self.bribe_cost_per_influence * self.bribe_risk_per_10k

        if not self.adjust_risk(player_id, risk_gain):
            return False

        player_state["political_influence"] = influence + influence_gain

        self.save_state()
        return True

    # augmente le risque des joueurs et détermine lesquels sont détectés.
    def advance_risk(self):
        caught_players = []

        for player_id, player_state in self.players.items():
            risk = player_state.get("risk", 0.0)
            if risk <= 0:
                continue

            if not self.adjust_risk(player_id, self.risk_growth_per_check):
                raise ValueError(f"Risque invalide pour {player_id!r}")
            
            risk = player_state["risk"]

            # le risque actuel est une probabilité de se faire prendre.
            if random.random() < risk / 100:
                caught_players.append(player_id)

        return caught_players

    # réduit le facteur de risque du joueur et sauvegarde l'état
    def cover_traces(self, player_id):
        player_state = self.players.get(player_id)

        if player_state is None:
            return False

        risk = player_state.get("risk", 0.0)
        if (isinstance(risk,bool) or not isinstance(risk, (int, float)) 
            or not math.isfinite(risk) or not 0 < risk <= 100):
            return False

        if not self.adjust_risk(player_id, -self.cover_traces_reduction):
            return False

        self.save_state()
        return True

    # organise les élections dans chaque pays et vérifie qui est président
    # dépendamment de l'influence politique
    def run_elections(self):
        for player_state in self.players.values():
            player_state["is_president"] = False

        players_by_country = {}
        for player_id, player_state in self.players.items():
            country = player_state["country"]
            players_by_country.setdefault(country, []).append((player_id, player_state))

        winners = {}

        for country, candidates in players_by_country.items():
            highest_influence = max(player_state["political_influence"] 
                                    for _, player_state in candidates)

            if highest_influence <= 50:
                continue

            # seul le joueur qui a le plus d'influence politique peut gagner les
            # élections. S'il y a une égalité, alors le gagnant va être déterminé
            # aléatoirement 
            finalists = [(player_id, player_state) for player_id, player_state 
                         in candidates if player_state["political_influence"] == highest_influence]

            winner_id, winner_state = random.choice(finalists)

            # avoir le plus d'influence ne donne pas une victoire garantie.
            # son influence détermine ses chances d'être élu.
            if random.random() < highest_influence / 100:
                winner_state["is_president"] = True
                winners[country] = winner_id

        return winners

    # modifie le facteur de risque d'un joueur tout en le conservant entre 0
    # et 100
    def adjust_risk(self, player_id, change):
        player_state = self.players.get(player_id)
        if player_state is None:
            return False

        risk = player_state.get("risk", 0.0)
        if (isinstance(risk, bool) or not isinstance(risk, (int, float)) 
            or not math.isfinite(risk) or not 0 <= risk <= 100 or isinstance(change, bool) 
            or not isinstance(change, (int, float)) or not math.isfinite(change)):
            return False

        player_state["risk"] = max(0.0, min(100.0, risk + change))
        return True

    # permet à un président d'imprimer de l'argent en diminuant l'influence politique et la santé fiscale
    def apply_presidential_money_printer(self, player_id):
        player_state = self.players.get(player_id)
        if player_state is None or not player_state.get("is_president", False):
            return False

        influence = player_state.get("political_influence")
        if (isinstance(influence, bool) or not isinstance(influence, (int, float)) or not math.isfinite(influence) 
            or influence < self.money_printer_influence_cost):
            return False

        country = player_state.get("country")
        if country not in self.fiscal_health:
            return False

        if not self.adjust_risk(player_id, self.money_printer_risk):
            return False

        player_state["political_influence"] = influence - self.money_printer_influence_cost
        new_health = self.adjust_health(self.fiscal_health[country] - self.money_printer_health_penalty)
        self.fiscal_health[country] = new_health

        history = self.fiscal_history.setdefault(country, [])
        history.append(new_health)
        if len(history) > self.fiscal_history_limit:
            del history[:-self.fiscal_history_limit]

        self.save_state()
        return True

    # déplace le joueur vers un pays qui n'est pas un paradis fiscal et qui
    # a une meilleure santé fiscale que celui du joueur
    def immigrate(self, player_id):
        player_state = self.players.get(player_id)
        if player_state is None:
            return None

        current_country = player_state.get("country")
        if current_country not in self.fiscal_health:
            return None

        current_health = self.fiscal_health[current_country]
        eligible_countries = [country for country in self.countries if country != current_country and country not in self.tax_haven_set 
                              and self.fiscal_health[country] > current_health]
        if not eligible_countries:
            return None

        new_country = random.choice(eligible_countries)
        player_state["country"] = new_country
        player_state["is_president"] = False
        player_state["political_influence"] = 0.0
        self.save_state()
        return new_country
