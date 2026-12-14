fluxstyle 0.2;
flow M{16px -> layout.padding;column(gap:12px) -> layout.children;}
bind #m to M;
flow A{12px -> layout.padding;#eef3f8 -> paint.background;10px -> paint.radius;2px -> paint.borderWidth;#1f4fa0 -> paint.borderColor;300px -> layout.maxWidth;}
bind #a to A;
flow L{row(gap:8px) -> layout.children;}
bind #linha to L;
flow C{100px -> layout.width;#fde2c4 -> paint.background;}
bind .c to C;
flow G{1 -> layout.grow;}
bind .g to G;
flow Q{row(gap:8px) -> layout.children;true -> layout.wrap;spaceBetween -> layout.justify;300px -> layout.width;}
bind #quebra to Q;
flow D{80px -> layout.width;#e3f4ea -> paint.background;}
bind .d to D;
flow H{2 -> text.lineHeight;20px -> layout.margin;#f0e0f0 -> paint.background;}
bind #alto to H;
