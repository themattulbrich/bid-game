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

- `qrcode.js`: [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) by Kazuhiko Arase, MIT License.

## Watching along

Tap Share during a game to show a QR code. Other phones that scan it get a live, read-only view, and can tap Share to show the same code to someone else. Updates travel through a small relay (`relay/bidgame_relay.py`), encrypted with a key that exists only in the link, so the relay can't read them. A link stops working after 12 quiet hours or when you tap Stop sharing. To run your own relay, start that script behind HTTPS with `ORIGINS` set to your site, and change `RELAY` in `index.html`.

## What is stored

Games and entry-mistake counts are stored only in your browser, apart from the encrypted updates above. `ANALYTICS_URL` in `index.html` is empty, so nothing is sent anywhere.
