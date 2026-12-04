package com.erpstock.stock.regles;

import com.erpstock.stock.configuration.ParametreService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController
@RequestMapping("/api/regles")
public class ReglesController {

    private final ParametreService parametres;

    public ReglesController(ParametreService parametres) {
        this.parametres = parametres;
    }

    // Règle de la Sortie : au-dessus du seuil, un responsable doit valider
    @GetMapping("/sortie")
    public Map<String, Object> sortie(@RequestParam int quantite) {
        int seuil = parametres.getInt("SORTIE_SEUIL_VALIDATION");
        return Map.of(
                "quantite", quantite,
                "seuil", seuil,
                "validationResponsable", quantite > seuil);
    }

    // Règle de la Réception : saisie du lot demandée ou non
    @GetMapping("/reception")
    public Map<String, Object> reception() {
        return Map.of(
                "lotObligatoire", parametres.getBoolean("LOTS_ACTIVE"),
                "controleQualite", parametres.getBoolean("QUALITE_CONTROLE_ACTIF"));
    }
}