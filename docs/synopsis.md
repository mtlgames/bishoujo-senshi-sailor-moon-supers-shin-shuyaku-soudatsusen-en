# Synopsis

A fighting game with a comic frame: the Inner Senshi quarrel over who should be the lead of the show, and settle it in a
tournament. The player picks one of six heroes (Moon, Mercury, Mars, Jupiter, Venus, Chibi Moon) and beats the other five. Then
the four Outer Senshi (Pluto, Neptune, Uranus, Saturn) turn up, impressed or amused, and ask to fight too (the hero's own
scrolling movie). Beat them all, and a victory movie shows the hero as the new lead; the title screen then carries her name.

Around each fight two portraits talk by voice: the hero first, then the opponent answers. After a win only the hero speaks. The
opponent of a line is in its speaker column (`hero > opponent`). Lines within a chapter belong to separate fights, in any order.

Who is who: Chibi Moon is Sailor Moon's daughter from the future and the next Queen's heir; she calls Pluto "Puu", Pluto calls
her "Small Lady". Saturn is her best friend, sickly as an ordinary girl. Venus was Sailor V before the others were Senshi, and is
known for mangling proverbs. Jupiter is strong, cooks well, and falls for anyone like the senior who broke her heart. Uranus
speaks as a man would. Sailor Moon is the future Queen, hence "Princess". Helios is the dream priest Chibi Moon loves in SuperS.
No late reveals.

`scripts:` lines are globs over row ids (`tools/batches.py`).

## Opening: the quarrel
scripts: OPHI_*

## Sailor Moon
scripts: 091_* MO_* 101_* 111_* WMO

## Sailor Mercury
scripts: 092_* MC_* 102_* 112_* WMC

## Sailor Mars
scripts: 093_* MR_* 103_* 113_* WMR

## Sailor Jupiter
scripts: 094_* JP_* 104_* 114_* WJP

## Sailor Venus
scripts: 095_* VI_* 105_* 115_* WVI

## Sailor Chibi Moon
scripts: 096_* CH_* 106_* 116_* WCH

## Shared: won, lost, continue, report card
scripts: 07_* 08_* 05_* card_*
