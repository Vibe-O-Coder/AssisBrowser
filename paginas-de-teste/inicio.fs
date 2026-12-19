fluxstyle 0.2;
flow Pagina{24px -> layout.padding;column(gap:16px) -> layout.children;760px -> layout.maxWidth;}
bind #pagina to Pagina;
flow Marca{32px -> text.size;#1f4fa0 -> paint.text;}
bind .marca to Marca;
flow Lema{17px -> text.size;#52606d -> paint.text;}
bind .lema to Lema;
flow Bloco{16px -> layout.padding;column(gap:8px) -> layout.children;#eef3f8 -> paint.background;10px -> paint.radius;}
bind .bloco to Bloco;
flow Titulo{20px -> text.size;#1f7a4d -> paint.text;}
bind .titulo to Titulo;
