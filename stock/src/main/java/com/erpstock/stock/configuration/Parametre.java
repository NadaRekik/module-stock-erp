package com.erpstock.stock.configuration;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.math.BigDecimal;

@Entity
@Table(name = "parametre")
public class Parametre {

    @Id
    @Column(name = "code")
    private String code;

    @Column(name = "valeur")
    private String valeur;

    @Column(name = "type")
    private String type;

    @Column(name = "valeur_min")
    private BigDecimal valeurMin;

    @Column(name = "valeur_max")
    private BigDecimal valeurMax;

    @Column(name = "valeur_par_defaut")
    private String valeurParDefaut;

    @Column(name = "processus")
    private String processus;

    @Column(name = "unite")
    private String unite;

    @Column(name = "description")
    private String description;

    public String getCode() { return code; }
    public void setCode(String code) { this.code = code; }

    public String getValeur() { return valeur; }
    public void setValeur(String valeur) { this.valeur = valeur; }

    public String getType() { return type; }
    public void setType(String type) { this.type = type; }

    public BigDecimal getValeurMin() { return valeurMin; }
    public void setValeurMin(BigDecimal valeurMin) { this.valeurMin = valeurMin; }

    public BigDecimal getValeurMax() { return valeurMax; }
    public void setValeurMax(BigDecimal valeurMax) { this.valeurMax = valeurMax; }

    public String getValeurParDefaut() { return valeurParDefaut; }
    public void setValeurParDefaut(String valeurParDefaut) { this.valeurParDefaut = valeurParDefaut; }

    public String getProcessus() { return processus; }
    public void setProcessus(String processus) { this.processus = processus; }

    public String getUnite() { return unite; }
    public void setUnite(String unite) { this.unite = unite; }

    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }
}