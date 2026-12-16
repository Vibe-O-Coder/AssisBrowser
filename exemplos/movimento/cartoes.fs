fluxstyle 0.3;

flow Card {
    input hovered: bool = self.hovered;
    #e3f4ea -> paint.background;
    16px -> layout.padding;
    choose(hovered, -12px, 0px) -> target.offsetY;
    choose(hovered, 1.04, 1) -> target.scale;
    choose(hovered, 1deg, 0deg) -> target.rotate;
}

bind .card to Card;
