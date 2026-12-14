fluxstyle 0.3;
flow M{24px -> layout.padding;column(gap:40px) -> layout.children;}
bind #m to M;
flow L{row(gap:40px) -> layout.children;}
bind #linha to L;
flow R{150px -> layout.width;12px -> layout.padding;#1f4fa0 -> paint.background;#ffffff -> paint.text;8px -> paint.radius;15deg -> target.rotate;}
bind #r to R;
flow S{150px -> layout.width;12px -> layout.padding;#1f7a4d -> paint.background;#ffffff -> paint.text;1.5 -> target.scale;}
bind #s to S;
flow O{150px -> layout.width;12px -> layout.padding;#c0392b -> paint.background;#ffffff -> paint.text;0.4 -> target.opacity;}
bind #o to O;
flow N{#eef3f8 -> paint.background;}
bind #n to N;
