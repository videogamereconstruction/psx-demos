// written by sound/score.py
#define SND_FILM_TICKS 16140
#define SND_SCORE_BYTES (26 * 1024) // main memory the driver keeps for the score
static const unsigned short SND_CANDLE_AT[12] = {9180, 9205, 9255, 9280, 9330, 9355, 9380, 9405, 9480, 9505, 9555, 9580}; // film ticks (1/60 s) for the twelve FX_CANDLE calls: the rhythm of the tune
