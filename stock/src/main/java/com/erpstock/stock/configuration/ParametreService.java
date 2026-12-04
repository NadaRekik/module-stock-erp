package com.erpstock.stock.configuration;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.util.List;
import java.util.Optional;

@Service
public class ParametreService {

    private final ParametreRepository repository;

    public ParametreService(ParametreRepository repository) {
        this.repository = repository;
    }

    private Parametre trouver(String code) {
        return repository.findById(code)
                .orElseThrow(() -> new IllegalStateException("Paramètre introuvable : " + code));
    }

    public String getString(String code) {
        return trouver(code).getValeur();
    }

    public boolean getBoolean(String code) {
        return Boolean.parseBoolean(trouver(code).getValeur());
    }

    public int getInt(String code) {
        return Integer.parseInt(trouver(code).getValeur());
    }

    public List<Parametre> lister() {
        return repository.findAll();
    }

    public Optional<Parametre> chercher(String code) {
        return repository.findById(code);
    }

    @Transactional
    public Parametre modifier(String code, String nouvelleValeur) {
        Parametre parametre = repository.findById(code)
                .orElseThrow(() -> new ParametreIntrouvableException(code));
        String valeur = nouvelleValeur.trim();
        verifier(parametre, valeur);
        parametre.setValeur(valeur);
        return repository.save(parametre);
    }

    private void verifier(Parametre p, String valeur) {
        switch (p.getType()) {
            case "BOOLEEN" -> {
                if (!valeur.equals("true") && !valeur.equals("false")) {
                    throw new ValeurInvalideException("La valeur doit être true ou false");
                }
            }
            case "ENTIER" -> {
                int nombre;
                try {
                    nombre = Integer.parseInt(valeur);
                } catch (NumberFormatException e) {
                    throw new ValeurInvalideException("La valeur doit être un nombre entier");
                }
                verifierLimites(p, BigDecimal.valueOf(nombre));
            }
            case "DECIMAL" -> {
                BigDecimal nombre;
                try {
                    nombre = new BigDecimal(valeur);
                } catch (NumberFormatException e) {
                    throw new ValeurInvalideException("La valeur doit être un nombre décimal");
                }
                verifierLimites(p, nombre);
            }
            case "TEXTE" -> { }
            default -> throw new IllegalStateException("Type de paramètre inconnu : " + p.getType());
        }
    }

    private void verifierLimites(Parametre p, BigDecimal nombre) {
        if (p.getValeurMin() != null && nombre.compareTo(p.getValeurMin()) < 0) {
            throw new ValeurInvalideException("La valeur doit être au moins " + p.getValeurMin());
        }
        if (p.getValeurMax() != null && nombre.compareTo(p.getValeurMax()) > 0) {
            throw new ValeurInvalideException("La valeur doit être au plus " + p.getValeurMax());
        }
    }
}