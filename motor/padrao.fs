fluxstyle 0.2;
// Folha padrão do AssisBrowser (como o html.css do Firefox), em FluxStyle 0.2.
// É avaliada à parte da folha da página: em cada nó, uma propriedade que a
// página produz substitui a daqui. Não há cascata nem especificidade.
// Depois de editar: python3 tools/gerar-padrao.py

// Espaço entre blocos.
style body, main, section, article, aside, header, footer, nav, form, quote, figure, details {
    children: column(gap: 12px);
}
style list { children: column(gap: 4px); }

// Títulos.
style heading[level=1] { fontSize: 30px; fontWeight: 700; }
style heading[level=2] { fontSize: 24px; fontWeight: 700; }
style heading[level=3] { fontSize: 20px; fontWeight: 700; }
style heading[level=4], heading[level=5], heading[level=6] { fontSize: 16px; fontWeight: 700; }

// Texto secundário. As cores da legenda e da citação ficam no motor
// (pageframe), para cada tema do navegador trocá-las junto com o resto.
style caption { fontSize: 14px; }
style preformatted { fontSize: 14px; }
