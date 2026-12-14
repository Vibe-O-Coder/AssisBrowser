flow Pagina{24px -> layout.padding;column(gap:16px) -> layout.children;}
bind #pagina to Pagina;
flow Marca{32px -> text.size;#1f4fa0 -> paint.text;}
bind .marca to Marca;
flow Lema{18px -> text.size;#52606d -> paint.text;}
bind .lema to Lema;
flow Cartoes{row(gap:16px) -> layout.children;}
bind #cartoes to Cartoes;
flow Cartao{280px -> layout.width;16px -> layout.padding;column(gap:8px) -> layout.children;#eef3f8 -> paint.background;}
bind .cartao to Cartao;
flow CartaoTitulo{20px -> text.size;#1f7a4d -> paint.text;}
bind .cartao-titulo to CartaoTitulo;
flow Acao{260px -> layout.width;12px -> layout.padding;#1f4fa0 -> paint.background;#ffffff -> paint.text;}
bind .acao to Acao;
