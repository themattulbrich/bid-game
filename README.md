# The Bid Game

A scorekeeper for a trick-bidding card game played with a standard 52-card deck. It runs entirely in the browser, on one phone or tablet.

Play it: https://themattulbrich.github.io/bid-game/

## Rules

- The first hand deals the whole deck evenly and sets any remainder aside. Each hand after that is one card smaller.
- Starting with the player after the dealer, everyone bids how many tricks they will take.
- You score one point per trick taken, plus 10 if you took exactly what you bid.
- The deal moves clockwise. The game ends after the one-card hand, or whenever you choose.

## Files

- `index.html`: the whole game. There is no build step.
- `playfair.woff2`: Playfair Display, under the SIL Open Font License (`playfair-LICENSE.txt`).

Games and entry-mistake counts are stored only in your browser. `ANALYTICS_URL` in `index.html` is empty, so nothing is sent anywhere.
