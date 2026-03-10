"""
Slay the Spire Knowledge Base — Expert-curated game knowledge for AI decisions.

Enemy tactics, card evaluation, event guide, archetype templates.
Baseline from high-level community consensus; refined by data pipeline.
"""

# ═══════════════════════════════════════════════════════════════════════════
# ENEMY WARNINGS — Critical combat rules, auto-injected into state output.
# Getting these wrong = instant run-ending mistakes.
# ═══════════════════════════════════════════════════════════════════════════

ENEMY_WARNINGS = {
    # Act 1 Elites
    "Gremlin Nob": "!! +2 STR per Skill you play. Attacks ONLY. Bash OK(vuln). Potions > Skills.",
    "Lagavulin": "!! Dormant 3 turns. Pre-buff then burst. After wake: -1 STR/-1 DEX per 2 turns.",
    # Act 2 Elites
    "Book of Stabbing": "!! Multi-stab +1/turn. Kill ASAP. Scales faster than you.",
    "Gremlin Leader": "!! Summons gremlins. Kill minions first (they buff him). AoE very strong.",
    "Slavers": "!! 3-phase. Kill Blue(Weak) > Red(Entangle) > Taskmaster. Don't let debuffs stack.",
    # Act 2 Bosses
    "The Champ": "!! <50%HP triggers Execute: buffs+STR+debuffs you. Burst from >50% to dead in 1 turn.",
    # Act 3 Bosses
    "Awakened One": "!! +2 STR per Power in Phase1. NO POWERS until Phase2. Save all powers.",
    "Time Eater": "!! 12 cards played → heals 32HP+cleanses. Track cards/turn. No 0-cost spam.",
    "Donu": "!! Scales STR. Kill Donu FIRST, Deca just blocks.",
    "Deca": "!! Blocks for Donu. Kill Donu first.",
    # Act 3 Elites
    "Reptomancer": "!! Daggers deal 25+ if left alive. Kill ALL Daggers IMMEDIATELY before boss.",
    "Giant Head": "!! Applies Slow(draw -1). Front-load damage, fight gets worse each turn.",
    "Nemesis": "!! Goes Intangible (cap 1dmg). Wait out intangible turns, burst when vulnerable.",
    # Act 4
    "Spire Shield": "!! Buffs Spear. Kill Spear first(attacks), Shield is passive.",
    "Spire Spear": "!! Attacks hard. Kill first. Shield only buffs.",
    "The Heart": "!! Beat of Death(1-2 dmg per card played). Need 60+block/turn. Artifact removes debuffs.",
    # Dangerous normals
    "Transient": "!! Fades(-10HP/turn). Just block, dies in 5 turns. Don't waste cards attacking.",
    "Chosen": "!! Hex: adds Daze per non-Attack played. Kill fast or play Attacks only.",
    "Snecko": "!! Randomizes hand costs. Can be exploited with high-cost cards.",
}

# ═══════════════════════════════════════════════════════════════════════════
# ENEMY TACTICS — Full tactics for all enemies, served via info() tool.
# ═══════════════════════════════════════════════════════════════════════════

ENEMY_TACTICS = {
    # ── Act 1 Normal ──
    "Cultist": "Ritual: +3(+4) STR/turn. Attacks grow fast. Kill in 2-3 turns.",
    "Jaw Worm": "Chomp T1 (11-12dmg). Block first turn. Cycles attack/buff/block.",
    "Blue Slaver": "Applies Weak. Low damage. Kill before debuffs stack.",
    "Red Slaver": "Applies Entangle (can't play attacks 1 turn). Higher damage. Kill first if paired.",
    "Fungi Beast": "Applies Vulnerable. Spore Cloud on death (2 Vulnerable). Kill when you can block aftermath.",
    "Louse": "Random 5-7 damage. Curl Up gives block on first hit. Low threat.",
    "Looter": "Steals gold then flees. Kill fast to keep gold. Escapes after ~2 turns.",
    "Spike Slime L": "Multi-hit + Frail. Splits at <50%HP into 2 small slimes.",
    "Acid Slime L": "Weak + Corrosive (Slimed card). Splits at <50%HP into 2 small slimes.",
    "3 Louses": "AoE preferred. Kill highest damage first. Block efficiently.",
    "2 Fungi Beasts": "Kill one at a time. Brace for Vulnerable on death.",
    "Exordium Thugs": "Slaver pairs. Kill Blue Slaver first (Weak is worse than Entangle).",
    "Exordium Wildlife": "Louse/Fungi pairs. Low threat. Good for setup.",
    "Small Slimes": "After Large slime splits. AoE cleans up. Low individual threat.",
    # ── Act 1 Elites ──
    "Gremlin Nob": "Skull Bash: +2 STR per Skill you play. Only play Attacks. Bash applies Vuln which helps. Use potions instead of defensive skills. Has ~85HP.",
    "Lagavulin": "Starts dormant (asleep). Wakes after 3 turns OR if you deal damage. Option: pre-buff 3 turns then burst. After wake: Siphon Soul (-1 STR, -1 DEX) every 2 turns. Kill fast once awake. ~112HP.",
    "3 Sentries": "Two attack, one dazes. Rotate pattern. Kill one to reduce total damage. AoE helps. ~40HP each.",
    # ── Act 1 Bosses ──
    "The Guardian": "Mode Shift at ~30-40HP threshold: gains 20 block + thorns. Need burst damage to push through. Sharp Hide (thorns) in defensive mode. ~240HP total.",
    "Hexaghost": "Inferno T1: 6×2(=12) or 6×6(=36) based on your card plays. Block heavily T1. After T1 follows pattern of attacks and Inflame. ~250HP.",
    "Slime Boss": "Splits at <50%HP into 2 large slimes. Need burst to kill halves AND AoE for small slimes after. Goop Spray applies Slimed. ~150HP.",
    # ── Act 2 Normal ──
    "Chosen": "Hex: adds Daze to draw per non-Attack card played. Poke(5) + Debilitate(Vulnerable). Kill fast. ~95HP.",
    "Shelled Parasite": "High HP(~68). Plated Armor (reduce damage taken). Fell + Suck applies Frail+Weak. Remove plated armor with multi-hits.",
    "Snake Plant": "Applies Frail. 2-hit attack pattern. ~75HP.",
    "Centurion": "Paired with Mystic. Fury(multi-hit). Kill Mystic first (heals Centurion).",
    "Mystic": "Heals Centurion for 16HP. Kill first. Low HP(~48).",
    "Byrd": "Flies (can't be hit normally until grounded). Multi-hits to ground it. Flight cycles.",
    "Spheric Guardian": "Starts with 40 Barricade block. First damage often absorbed. Slam(10)+Block cycle.",
    # ── Act 2 Elites ──
    "Book of Stabbing": "Multi-stab starts at 3-4 hits, +1 per turn. 6dmg per hit. Scales dangerously. Kill ASAP. ~160HP.",
    "Gremlin Leader": "Summons gremlins each turn. Rallies them (+3 STR buff). Kill minions to reduce threat. AoE strong. ~150HP.",
    "Taskmaster": "Third slaver. Appears after Blue+Red. Applies Weak. ~64HP.",
    # ── Act 2 Bosses ──
    "The Champ": "Phase 1: alternates attacks. Below 50%HP: Execute(metalicize+STR+removes your buffs). Strategy: burst from >50% to dead in one big turn. ~420HP.",
    "Automaton": "Hyper Beam: massive damage + removes all your powers. Has consistent damage pattern. Need reliable block without relying on powers. ~190HP.",
    "Collector": "Summons 2 Torch Head minions. Mega Debuff (Weak+Vulnerable+Frail). Kill minions, then boss. AoE helps. ~282HP.",
    # ── Act 3 Normal ──
    "Transient": "999HP but loses 10HP/turn. Attacks for 30+/turn. Just block, dies in 5 turns. Don't waste damage.",
    "Giant Head": "Slow debuff: -1 draw per turn. High HP(~500). Front-load damage. Gets worse every turn.",
    "Nemesis": "Goes Intangible(cap 1 dmg per hit). Burns cards. Cycle: 2 turns attack, 1 turn intangible. Wait out intangible, burst when not.",
    "Reptomancer": "Summons Daggers(~20HP each). Daggers hit for 25+. Kill Daggers IMMEDIATELY. Boss ~200HP.",
    "Orb Walker": "Applies Metalicize. Laser damage. ~100HP.",
    "Darklings": "3 darklings. Revive unless all killed same turn. AoE burst to kill all at once.",
    "Writhing Mass": "Reactive: copies your action type. Curious Probe copies random. High HP(~160).",
    "Maw": "Yawn(Frail). Slam(25-30). Drool(5×3-4). Cycle. ~300HP.",
    "Spire Growth": "Constrict: persistent damage per turn. High HP. Kill fast before constrict stacks.",
    # ── Act 3 Bosses ──
    "Awakened One": "Phase 1(~300HP): +2 STR per Power played. Only use Attacks+Skills. Phase 2(~300HP): all Powers OK. Revives with full buffs. Save scaling for Phase 2.",
    "Time Eater": "~456HP. After 12 cards played: Haste(heal 32HP + cleanse debuffs). Efficient plays, don't spam 0-cost. End turn before 12 if possible. Strength/scaling beats him.",
    "Donu and Deca": "Donu(~250HP): +3 STR/turn to both. Deca(~250HP): 10 Block/turn to both. Kill Donu first (scaling), then Deca is harmless.",
    # ── Act 4 ──
    "Spire Shield": "~120HP. Bash(12-14). Gives Spear STR. Kill Spear first, Shield is support.",
    "Spire Spear": "~160HP. Multi-hit attacks. Burns cards. Kill first.",
    "The Heart": "~800HP. Invincible buff (cap 200dmg/turn for 2 turns). Beat of Death(1-2 per card). Need consistent 60+block/turn. Turn 2 onward: scales massively. Artifact removes debuffs.",
}

# ═══════════════════════════════════════════════════════════════════════════
# CARD TIERS — Per character. Format: "Card": "T|note"
# T = S(always pick) A(usually pick) B(context/synergy) C(rarely) D(avoid)
# Based on high-level community consensus (A15+). Refined by data pipeline.
# ═══════════════════════════════════════════════════════════════════════════

CARDS = {
    "IRONCLAD": {
        # S-tier
        "Offering": "S|Best draw. -6HP +2E draw3. Always pick. Upg: priority.",
        "Corruption": "S|Skills cost 0+exhaust. Engine with Feel No Pain/Dark Embrace.",
        "Impervious": "S|30(40) block. Best defensive card. Always pick.",
        "Reaper": "S|Heal all unblocked dmg to ALL enemies. Insane with STR.",
        "Feed": "S|Kill→+3(4) maxHP. Permanent scaling. Best in Act1. Upg: priority.",
        "Demon Form": "S|+2(3) STR/turn. Slow but wins bosses. Pick for long fights.",
        "Barricade": "S|Block carries over. Enables Body Slam/Entrench combo.",
        # A-tier
        "Shrug It Off": "A|8(11) block+draw1. Best common. Always pick.",
        "Battle Trance": "A|Draw 3(4). No discard. Great draw.",
        "Flame Barrier": "A|4(7) block+4(7) dmg/hit taken. Amazing vs multi-hit.",
        "Feel No Pain": "A|+3(4) block per exhaust. Core for exhaust builds.",
        "Dark Embrace": "A|Draw 1 per exhaust. Engine piece. Pick with exhaust.",
        "Inflame": "A|+2(3) STR permanent. Always good.",
        "Spot Weakness": "A|+3(4) STR if enemy ATK intent. Conditional but strong.",
        "Limit Break": "A|Double STR. Win condition. Amazing with any STR source.",
        "True Grit": "A|7(9) block, exhaust random(chosen+). Great upgraded.",
        "Clothesline": "A|12(14) dmg+2 Weak. Solid early damage+utility.",
        "Disarm": "A|-2(-3) STR to enemy. Incredible vs big attacks. Exhausts.",
        "Uppercut": "A|13 dmg+Weak+Vuln. Premium debuff card.",
        "Whirlwind": "A|AoE X-cost. Scales with energy. Top AoE.",
        "Immolate": "A|21(28) AoE+Burn. Best Ironclad AoE. Always pick.",
        "Heavy Blade": "A|14 dmg+5(10)×STR multiplier. Core STR payoff.",
        "Metallicize": "A|+3(4) block/turn passive. Reliable defense.",
        "Pommel Strike": "A|9(10) dmg+draw1. Smooth.",
        "Shockwave": "A|15 AoE+Weak+Vuln. Exhausts. Premium.",
        "Seeing Red": "A|Gain 2E. Exhaust. Good with Corruption.",
        "Ghostly Armor": "A|10(13) block, ethereal. Good block.",
        # B-tier
        "Anger": "B|0-cost 6(8). Adds copy. OK early, clogs later.",
        "Armaments": "B|5 block+upg 1(ALL) in hand. Great upgraded.",
        "Body Slam": "B|Dmg=block. Win con with Barricade.",
        "Burning Pact": "B|Exhaust 1+draw 2(3). Draw+exhaust trigger.",
        "Carnage": "B|20(28) ethereal. Raw damage.",
        "Entrench": "B|Double block. Core with Barricade.",
        "Power Through": "B|15(20) block+2 Wounds. Good raw block.",
        "Second Wind": "B|Block per non-ATK+exhaust them. Good with exhaust.",
        "Fiend Fire": "B|Exhaust hand, 7(10)/card. Burst finisher.",
        "Dual Wield": "B|Copy ATK/Power 1(2)x. Good with key cards.",
        "Headbutt": "B|9(12)+topdeck from discard. Utility.",
        "Warcry": "B|Draw 1(2)+topdeck 1. Setup.",
        "Double Tap": "B|Next ATK plays twice. Great with Heavy Blade.",
        "Exhume": "B|Retrieve exhausted card. Exhaust deck utility.",
        "Berserk": "B|2 Vuln to self+1E/turn. Risky but powerful.",
        "Sentinel": "B|5(8) block+2(3)E on exhaust. Energy+exhaust.",
        "Rage": "B|+3(5) block/ATK played. ATK-heavy decks.",
        "Combust": "B|-1HP/turn+5(7) to ALL. Passive AoE.",
        "Fire Breathing": "B|6(10) to ALL per Status. Niche but powerful.",
        "Evolve": "B|Draw when Status drawn. Niche but strong.",
        "Rampage": "B|8+5(8)/play. Slow scaling.",
        "Infernal Blade": "B|Random 0-cost ATK. Fun but random.",
        # C-tier (brief)
        "Clash": "C|14(18) only-ATK hand. Too conditional.",
        "Flex": "C|+2(4) temp STR. Mostly bad unless Limit Break.",
        "Iron Wave": "C|5+5 both. Mediocre.",
        "Perfected Strike": "C|Needs Strike deck. Niche.",
        "Twin Strike": "C|5+5(7+7). OK early only.",
        "Hemokinesis": "C|15(20)-2HP. OK early.",
        "Wild Strike": "C|12(17)+Wound. Damage with downside.",
        "Pummel": "C|2×4(2×5). OK with STR.",
        "Searing Blow": "C|Multi-upgrade scaling. Interesting but slow.",
        "Sever Soul": "C|16(22)+exhaust non-ATK. Risky.",
        # D-tier
        "Havoc": "D|Play top card+exhaust. Random. Skip.",
        "Reckless Charge": "D|7(10)+Daze. Skip.",
        "Bludgeon": "D|32(42) 3-cost. Too expensive.",
        "Brutality": "D|-1HP/turn+draw1. Rarely worth it.",
        "Juggernaut": "D|Dmg per block gained. Too conditional.",
        "Rupture": "D|+1(2) STR on HP loss from card. Too niche.",
    },
    "SILENT": {
        # S-tier
        "Wraith Form": "S|+2(3) Intangible. Best defensive card in game. Always pick.",
        "Adrenaline": "S|+1E+draw2. 0-cost. Always pick.",
        "Catalyst": "S|Double(triple) poison. Win condition. Pick with poison.",
        "Corpse Explosion": "S|On death: dmg=maxHP to ALL. AoE solution. Always pick.",
        "Malaise": "S|X-cost: -X STR+Weak. Shuts down any enemy.",
        "After Image": "S|+1 block per card played. Incredible passive defense.",
        # A-tier
        "Footwork": "A|+2(3) DEX permanent. Core scaling. Always pick.",
        "Noxious Fumes": "A|2(3) poison to ALL/turn. Passive scaling. Always pick.",
        "Well-Laid Plans": "A|Retain 1(2) card/turn. Incredible consistency.",
        "Leg Sweep": "A|11(14) block+2 Weak. Strong defense.",
        "Dash": "A|10(13) dmg+10(13) block. Efficient.",
        "Blade Dance": "A|3(4) Shivs(4 dmg each). Good with DEX/Accuracy.",
        "Backstab": "A|11(15) dmg, innate. Free T1 damage.",
        "Bouncing Flask": "A|3(4) hits of 3 poison randomly. Good multi-target poison.",
        "Deadly Poison": "A|5(7) poison. Core early poison.",
        "Escape Plan": "A|Draw1+3(5) block if next is Skill. Good draw.",
        "Die Die Die": "A|13(17) AoE+exhaust. Strong AoE.",
        "Predator": "A|15(20) dmg+draw2 next turn. Good draw engine.",
        "Terror": "A|99 Vulnerable. 1(0)-cost. Amazing debuff.",
        "Concentrate": "A|-3 hand+2E. Good with Well-Laid Plans.",
        "Neutralize": "A|Starter. 3(4) dmg+1(2) Weak. Upgrade priority.",
        "Dagger Spray": "A|4+4(6+6) AoE. Good early AoE.",
        # B-tier
        "Accuracy": "B|+4(6) Shiv dmg. Core for Shiv build.",
        "Calculated Gamble": "B|Discard hand+draw same amount. Cycling.",
        "Cloak and Dagger": "B|6 block+1(2) Shiv. Decent.",
        "Dodge and Roll": "B|4(6) block now+next turn. Consistent.",
        "Envenom": "B|+1 poison per ATK dmg. Good with multi-hits.",
        "Night Terror": "B|Exhaust+draw for ALL enemy HP. Good in exhaust.",
        "Phantasmal Killer": "B|Double dmg next turn. Big burst setup.",
        "Setup": "B|Retain card+0 cost. Combo enabler.",
        "Tactician": "B|0-cost discard. On discard: +1(2)E.",
        "Tools of the Trade": "B|Draw1+discard1/turn. Consistency.",
        "Outmaneuver": "B|+2(3)E next turn. Energy.",
        "Flechettes": "B|4(6) per Skill in hand. Good with Skills.",
        "Eviscerate": "B|7+7+7(9+9+9). Discount on discard.",
        "Infinite Blades": "B|1 Shiv/turn. Slow but persistent.",
        "Reflex": "B|Draw 2(3) when discarded. Combo piece.",
        "Expertise": "B|Draw to 6(7) hand. Situational.",
        "Burst": "B|Next Skill plays twice. Good with key Skills.",
        # C-tier
        "Bane": "C|7(10), double if poisoned. Mediocre.",
        "Dagger Throw": "C|9(12)+draw1+discard1. OK.",
        "Flying Knee": "C|8(11)+1E next turn. OK.",
        "Heel Hook": "C|5(8)+draw1 if Weak. Conditional.",
        "Masterful Stab": "C|12(16). Cheaper when cards played. Awkward.",
        "Poisoned Stab": "C|6(8)+3(4) poison. Mediocre.",
        "Quick Slash": "C|8(12)+draw1. OK filler.",
        "Riddle with Holes": "C|3×4(3×5). OK with poison/envenom.",
        "Sucker Punch": "C|7(9)+1(2) Weak. Light debuff.",
        "Slice": "C|6(9) 0-cost. Filler.",
        "Skewer": "C|X-cost: 7(10)×X. Worse Whirlwind.",
        "Storm of Steel": "C|Discard hand→Shivs. Niche.",
        # D-tier
        "Choke": "D|12(16), +3(5)/card. Sounds OK but usually bad.",
        "Grand Finale": "D|50(60) if draw pile empty. Too hard to set up.",
        "Unload": "D|14(18)+discard non-ATK. Bad.",
    },
    "DEFECT": {
        # S-tier
        "Defragment": "S|+1(2) Focus. Core scaling. Always pick.",
        "Echo Form": "S|First card/turn plays twice. Ethereal. Incredible.",
        "Glacier": "S|7(10) block+2 Frost orbs. Best defensive card.",
        "Electrodynamics": "S|Lightning hits ALL. 2 Lightning orbs. AoE solution.",
        "Biased Cognition": "S|+4(5) Focus, -1 Focus/turn. Massive burst. Use with Artifact.",
        # A-tier
        "Capacitor": "A|+2(3) orb slots. More orbs=more value.",
        "Coolheaded": "A|3(6) block+1 Frost+draw1. Efficient.",
        "Cold Snap": "A|6(9) dmg+1 Frost. Good early.",
        "Doom and Gloom": "A|10(14) dmg+1 Dark orb. Scaling damage.",
        "Chill": "A|1 Frost per enemy. AoE freeze.",
        "Consume": "A|-1 orb slot+3(5) Focus. Great trade usually.",
        "Hologram": "A|3(5) block+retrieve card from discard.",
        "Self Repair": "A|Heal 7(10)/combat. Sustain.",
        "Seek": "A|Choose 1(2) from draw pile. 0-cost. Consistency.",
        "Buffer": "A|Prevent next damage 1(2) times. Strong.",
        "Core Surge": "A|11(15)+1 Artifact. Block debuffs.",
        "Loop": "A|Passive orb fires start of turn. Double orb value.",
        "Static Discharge": "A|On HP loss: 1(2) Lightning. Defensive orb gen.",
        "Zap": "A|Starter. 1 Lightning orb. Upgrade: priority(0-cost→generates).",
        "Compile Driver": "A|7(10)+draw per unique orb type. Multi-orb draw.",
        # B-tier
        "Ball Lightning": "B|7(10)+1 Lightning. OK early.",
        "Beam Cell": "B|3(4)+Vulnerable. Light debuff.",
        "Chaos": "B|1 random orb. Unreliable.",
        "Charge Battery": "B|7(10) block+1E next turn.",
        "Claw": "B|3 dmg+2/Claw played. Meme but works.",
        "Darkness": "B|1 Dark orb. Dark orbs scale.",
        "Force Field": "B|4×(powers played) block. Niche.",
        "Fusion": "B|1 Plasma orb. Energy orb.",
        "Genetic Algorithm": "B|1 block+1/combat. Scaling block.",
        "Hyperbeam": "B|26(34) AoE-3 Focus. Big AoE but Focus cost hurts.",
        "Overclock": "B|Draw2+Burn in discard. Draw.",
        "Recycle": "B|Exhaust card+E=its cost. Energy.",
        "Reprogram": "B|-1 Focus+1 STR+1 DEX. Trade.",
        "Sunder": "B|24(32)+gain 3E if kill. Conditional energy.",
        "Tempest": "B|X Lightning orbs. X-cost burst.",
        "White Noise": "B|Random Power 0-cost. Inconsistent.",
        "All For One": "B|10(14)+retrieve all 0-cost from discard. Claw deck.",
        "Creative AI": "B|Random Power/turn. Slow but scaling.",
        "Machine Learning": "B|Draw+1/turn. Power. Good.",
        # C-tier
        "Go for the Eyes": "C|3(4)+2 Weak if ATK intent. Conditional.",
        "Leap": "C|9(12) block. Just block.",
        "Rebound": "C|9(12)+topdeck next. Niche.",
        "Stack": "C|Block=discard pile size. Variable.",
        "Streamline": "C|15(20)-2 cost/play. Gets better but slow.",
        "Sweeping Beam": "C|6(9) AoE+draw1. Light AoE.",
        "Turbo": "C|+2E+Void in discard. Energy now, pain later.",
        "Aggregate": "C|Draw pile/4(3) → gain E. Variable.",
        "Blizzard": "C|2(3)×Frost channeled. Niche.",
        "Thunder Strike": "C|7(9)×Lightning channeled. Niche.",
        "Multi Cast": "C|Evoke X times. X-cost. Expensive.",
        "Meteor Strike": "C|24(30)+3 Plasma. 5-cost. Needs energy.",
        "Rainbow": "C|1 each orb. Exhaust. Versatile but not great.",
        # D-tier
        "Hello World": "D|Random common/turn. Too slow+weak.",
        "Rip and Tear": "D|7+7(9+9) random. Unreliable.",
        "Scrape": "D|7(10)+draw4 discard non-0-cost. Niche.",
        "Storm": "D|Lightning per Power. Needs many Powers.",
        "Double Energy": "D|Double current E. Situational.",
        "Fission": "D|Remove all orbs+draw+E per orb. Loses orbs.",
    },
    "WATCHER": {
        # S-tier
        "Blasphemy": "S|Enter Divinity(3×dmg). Die next turn. Win condition.",
        "Lesson Learned": "S|Kill→perm upgrade random card. Insane long-term value.",
        "Scrawl": "S|Draw until 10 hand. 1(0)-cost. Incredible.",
        "Vault": "S|3(2)-cost. End turn but don't end turn. Extra turn.",
        # A-tier
        "Tantrum": "A|3×4(3×5)+enter Wrath. Best Wrath entry.",
        "Rushdown": "A|Draw 2 per Calm entry. Engine piece.",
        "Mental Fortress": "A|+4(6) block per stance change. Core scaling.",
        "Talk to the Hand": "A|Deal dmg→2(3) block per ATK to that enemy. Incredible scaling.",
        "Wallop": "A|9(12) dmg+block=dmg dealt(unblocked). Efficient.",
        "Eruption": "A|Starter. 9 dmg+enter Wrath. Upgrade: 2→1 cost. PRIORITY upgrade.",
        "Vigilance": "A|Starter. 8(12) block+enter Calm. Good.",
        "Empty Fist": "A|9(14)+exit stance. Good stance cycling.",
        "Empty Body": "A|7(10) block+exit stance. Defensive cycling.",
        "Halt": "A|3(4)+block=missing HP in Wrath. Can be huge.",
        "Conclude": "A|12(16) AoE+end turn. Good Wrath finisher.",
        "Wave of the Hand": "A|When block: Weak. Defensive scaling.",
        "Flurry of Blows": "A|4(6) per stance change. 0-cost. Free damage.",
        "Like Water": "A|5(7) block/turn if in Calm. Passive defense.",
        "Fasting": "A|+3(4) STR+DEX but -1E/turn. Strong if short fight.",
        "Deceive Reality": "A|4(7) block+Miracle(0-cost 1E). Good.",
        "Inner Peace": "A|If Calm:draw7. Else:enter Calm. Incredible.",
        "Ragnarok": "A|5×5(5×6) random hits+enter Wrath. Burst.",
        "Worship": "A|+5 Mantra. Divinity path.",
        "Devotion": "A|+3(5) Mantra/turn. Divinity engine.",
        "Pray": "A|+3(5) Mantra+1 Insight(retain draw). Good.",
        "Wheel Kick": "A|15(20)+draw2. Good damage+draw.",
        "Protect": "A|12(16) block+retain. Flexible.",
        # B-tier
        "Crescendo": "B|Enter Wrath 1(0)-cost. Exhaust. Cheap Wrath.",
        "Tranquility": "B|Enter Calm 1(0)-cost. Exhaust. Cheap Calm.",
        "Swivel": "B|8(11) block+next ATK extra dmg. Combo.",
        "Sanctity": "B|6(9) block+draw2 if Power in hand.",
        "Sash Whip": "B|8(11)+1 Weak if ATK intent. Conditional debuff.",
        "Bowling Bash": "B|7(10)×enemies. Multi-target. AoE.",
        "Follow Up": "B|7(11)+draw1 if ATK last. Combo.",
        "Reach Heaven": "B|10(15)+Through Violence in draw. Cycle.",
        "Nirvana": "B|+3(4) block per Scry. Scry deck.",
        "Third Eye": "B|7(9) block+Scry3(5). OK.",
        "Perseverance": "B|5(7) block, +2(3)/play retain. Scaling.",
        "Foresight": "B|Scry 3(4)/turn. Consistency.",
        "Just Lucky": "B|3(4)+Scry1+block3(4). Filler.",
        "Cut Through Fate": "B|7(9)+Scry2(3)+draw1. OK.",
        "Collect": "B|Gain Miracle ×X. X-cost. Energy bank.",
        "Wish": "B|+3 STR or +3 DEX or gold. Exhaust. Choose.",
        "Judgment": "B|If HP≤30(40): kill. Finisher.",
        "Alpha": "B|Innate→Omega(50 AoE/turn). Slow but wins.",
        "Brilliance": "B|12+Mantra gained. Divinity payoff.",
        "Spirit Shield": "B|Block×cards in hand. Can be huge.",
        "Battle Hymn": "B|1 Smite/turn. Slow.",
        "Deus Ex Machina": "B|2 Miracles when drawn. Autoplay.",
        "Establishment": "B|-1 cost per retain. Retain deck.",
        "Master Reality": "B|Created cards are upgraded. Niche.",
        # C-tier
        "Flying Sleeves": "C|4+4(6+6)+retain. OK.",
        "Consecrate": "C|5(8) AoE. Light.",
        "Pressure Points": "C|8(11) Mark. Mark deck. Niche.",
        "Prostrate": "C|4 block+2 Mantra. Light.",
        "Sands of Time": "C|20(26) retain-1 cost/turn. Slow.",
        "Crush Joints": "C|8(10)+1 Vuln if Skill last. Conditional.",
        "Evaluate": "C|6(10) block+Insight(draw) in discard.",
        "Carve Reality": "C|10(15)+Smite(12 retain) in discard.",
        "Wreath of Flame": "C|Next ATK +5(8). Setup.",
        "Windmill Strike": "C|7(10)+4(5)/retain. Slow.",
        "Meditate": "C|Enter Calm+retain 1(2). End turn. Utility.",
        "Omniscience": "C|Play card from draw twice. 4(3)-cost. Expensive.",
        "Conjure Blade": "C|Create X-cost Expunger. Expensive.",
        "Signature Move": "C|30(40) only if no ATK in hand. Too conditional.",
        "Foreign Influence": "C|Random colorless ATK 0-cost. Random.",
        # D-tier
        "Indignation": "D|Wrath→3(5) Vuln to ALL, else→Wrath. Bad.",
        "Wave Crest": "D|Wrath→12(16). Too conditional.",
        "Weave": "D|4(6) auto-play on Scry. Filler.",
        "Smite": "D|12(16) retain. Generated card, not picked.",
        "Insight": "D|Draw2 retain. Generated, not picked.",
    },
}

# ═══════════════════════════════════════════════════════════════════════════
# EVENT GUIDE — Optimal choices for each event.
# Format: "choices: [Choice=Effect(Rating)]"
# ═══════════════════════════════════════════════════════════════════════════

EVENTS = {
    # ── Act 1 ──
    "Living Wall": "[Forget=Remove(A)] [Change=Transform(B)] [Grow=Upgrade(C)]. Remove usually best for thinning.",
    "Big Fish": "[Eat=Heal5(B)] [Banana=Relic+maxHP-3(A)] [Donut=Curse+Relic(B)]. Banana usually best.",
    "Golden Idol": "Take idol(+gold event). Can remove curse later. Take if removal planned.",
    "Scrap Ooze": "Costs 3-5HP per attempt for relic. Usually worth 2-3 tries.",
    "Shining Light": "Upgrade 2 random. Always take. Free value.",
    "The Cleric": "[Heal(B)] [Purify=Remove(A)]. Remove is usually better.",
    "World of Goop": "[Take Gold+1 Slimed(B)] [Leave(C)]. Take gold, Slimed is minor.",
    "Mushrooms": "[Stomp=Fight fungi for relic(A)] [Leave(C)]. Fight if deck can handle.",
    "Dead Adventurer": "Search corpse. Varies by character. Usually safe.",
    "Hypnotizing Colored Mushrooms": "[Eat=Heal25%+upgrade(A)] [Eat=damage(C)]. Depends on character. Often good.",
    "Wing Statue": "[Purify=Remove(A)] [Leave(B)]. Remove if you have bad cards.",
    "Screaming Skull": "Take Skull=relic+curse. Take if removal easy.",
    "Nest": "Take Gold from nest. Usually safe.",
    # ── Act 2 ──
    "Council of Ghosts": "[Accept=5 Apparitions+loseGold(S)]. ALWAYS ACCEPT. Best event in game.",
    "Vampires": "Replace Strikes with Bites+loseBlood. Good if deck has other damage. Lose Strikes=good.",
    "Knowing Skull": "Pay HP for card/gold/relic/colorless. 1HP/gold is efficient if HP is high.",
    "The Library": "Choose card from 20. Very strong. Good for finding key cards.",
    "The Joust": "Bet on winner. 50/50. Low/high bet risk assessment.",
    "Ancient Writing": "[Remove(A)] [Upgrade all Strikes+Defends(B)]. Remove usually better.",
    "Augmenter": "[Mutate=Transform(B)] [Upgrade(B)] [Leave(C)]. Context-dependent.",
    "Old Beggar": "[Give gold=Remove(A)] [Leave(C)]. Removal is valuable.",
    "Colosseum": "Fight 2 waves. Good rewards but costs HP. Take if strong.",
    "The Mausoleum": "Open sarcophagus. Relic or curse. Usually worth the risk.",
    "Masked Bandits": "[Fight(A if strong)] [Pay gold(B)] [Leave with nothing(C)].",
    "Forgotten Altar": "[Sacrifice=damage+relic(A)] [Desecrate=curse(B)] [Leave(C)]. Sacrifice usually best.",
    "Falling": "Lose a card from 3 choices. Try to lose worst card.",
    # ── Act 3 ──
    "Moai Head": "Heal 7/Heal+loseMaxHP. Worth it if HP is low.",
    "Mysterious Sphere": "Fight for relic. Take if deck is strong enough.",
    "Sensory Stone": "1-3 colorless cards. Usually good. Colorless has some strong options.",
    "Secret Portal": "Skip to boss. Only if deck is boss-ready.",
    "Tomb of Lord Red Mask": "[Give gold(A if rich)] [Leave(B)]. Gold for relic trade.",
    "Mind Bloom": "[Fight Act1 boss for relic(A)] [Heal full(B)] [Upgrade all(S if many upgrades)]. Context-dependent.",
    "The Divine Fountain": "[Purify=Remove ALL curses(S if cursed)] [Leave(A if clean)]. Always remove curses.",
    "Winding Halls": "[Madness(B)] [Writhe curse(C)] [Lose maxHP(B)]. Usually Madness or -maxHP.",
}

# ═══════════════════════════════════════════════════════════════════════════
# DECK ARCHETYPES — Templates for deck building direction.
# ═══════════════════════════════════════════════════════════════════════════

ARCHETYPES = {
    "IRONCLAD": {
        "Strength": "Core: Demon Form/Inflame/Spot Weakness + Heavy Blade/Limit Break + Reaper. Stack STR then burst. Heavy Blade scales quadratically with STR.",
        "Exhaust": "Core: Corruption + Feel No Pain + Dark Embrace. Skills cost 0+exhaust → draw+block per exhaust. Self-sustaining engine.",
        "Block": "Core: Barricade + Body Slam + Entrench. Block carries over → double → Body Slam for damage. Slow but safe.",
        "General Good Stuff": "Offering + Shrug It Off + Impervious + damage. No specific synergy needed. Strong cards carry.",
    },
    "SILENT": {
        "Poison": "Core: Noxious Fumes + Catalyst + Deadly Poison + Corpse Explosion. Stack poison passively, Catalyst to double/triple. Wins long fights.",
        "Shiv": "Core: Blade Dance + Accuracy + After Image + Infinite Blades. Many 0-cost shivs. Scales with DEX/Accuracy.",
        "Discard": "Core: Calculated Gamble + Tactician + Reflex + Eviscerate. Cycle cards for energy+draw.",
        "Wraith Form Stall": "Core: Wraith Form + Footwork + Leg Sweep + Well-Laid Plans. Go intangible, block with DEX, outlast enemies.",
    },
    "DEFECT": {
        "Frost Focus": "Core: Defragment + Glacier + Capacitor + Coolheaded. Stack Focus → Frost orbs block tons. Very defensive.",
        "Lightning Aggro": "Core: Electrodynamics + Ball Lightning + Cold Snap + Storm. Lightning AoE everything.",
        "Dark Scaling": "Core: Doom and Gloom + Darkness + Loop + Recursion. Dark orbs grow each turn. Slow but massive.",
        "Creative AI": "Core: Creative AI + Echo Form + Hologram. Random powers every turn. Unpredictable but powerful.",
        "Claw": "Core: Claw + All For One + Scrape + 0-cost cards. Meme but actually viable.",
    },
    "WATCHER": {
        "Stance Dance": "Core: Tantrum + Rushdown + Mental Fortress + Flurry of Blows. Change stances rapidly → block+draw+damage per change.",
        "Divinity": "Core: Worship + Devotion + Pray + Brilliance + Blasphemy. Build Mantra to 10 → Divinity(3× damage). Burst bosses.",
        "Retain Value": "Core: Protect + Perseverance + Windmill Strike + Establishment. Retain cards for scaling value.",
        "Pressure Points": "Core: Pressure Points only. Apply Mark → Mark=damage. Niche but strong if you find multiple copies.",
    },
}

# ═══════════════════════════════════════════════════════════════════════════
# KEY RELICS — Most impactful relics to know about.
# ═══════════════════════════════════════════════════════════════════════════

KEY_RELICS = {
    "Snecko Eye": "Randomize hand costs. AMAZING with high-cost cards (2+ cost). Avoids with 0-cost decks.",
    "Dead Branch": "Exhaust→random card. INSANE with Corruption(Ironclad) or exhaust decks.",
    "Runic Pyramid": "Retain entire hand. Amazing. Build around it. No discard penalty.",
    "Pandora's Box": "Transform all Strikes+Defends. High variance. Usually good.",
    "Velvet Choker": "6 cards/turn max. Avoid with 0-cost/shiv decks. Fine otherwise.",
    "Sozu": "No potions. +1 Energy. Take if you don't rely on potions.",
    "Philosopher's Stone": "+1 Energy, enemies +1 STR. Usually worth the trade.",
    "Cursed Key": "+1 Energy, gain curse on chest. Usually worth it. Remove curses.",
    "Ectoplasm": "+1 Energy, can't gain gold. Take in Act 3 only.",
    "Busted Crown": "+1 Energy, 2 fewer card choices. Take if deck is done/good.",
    "Coffee Dripper": "+1 Energy, can't rest. Take if HP is fine.",
    "Fusion Hammer": "+1 Energy, can't smith. Take if deck needs no upgrades.",
    "Mark of Pain": "+1 Energy, 2 Wounds per combat. OK with exhaust/evolve.",
    "Vajra": "+1 STR. Simple and effective.",
    "Girya": "Rest site: +1 STR (max 3). Good if you can skip resting.",
    "Ice Cream": "Energy carries over. Very strong. Enables big turns.",
    "Kunai": "3 ATK→+1 DEX. Great in ATK-heavy decks.",
    "Shuriken": "3 ATK→+1 STR. Great in ATK-heavy decks.",
    "Pen Nib": "Every 10th ATK: double damage. Free burst.",
    "Thread and Needle": "4 Plated Armor at combat start. Strong early.",
    "Tungsten Rod": "Reduce ALL HP loss by 1. Incredible with multi-hits and Beat of Death.",
    "Torii": "5+dmg reduced to 1. Insane vs multi-hit enemies.",
    "Incense Burner": "Every 6 turns: 1 Intangible. Time for bosses.",
    "Apparition": "Not a relic but from event. Intangible for 1 turn. Exhaust. ALWAYS take from Council.",
}


# ═══════════════════════════════════════════════════════════════════════════
# QUERY FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════

def get_enemy_warning(name: str) -> str | None:
    """Get critical warning for an enemy. Returns None if no warning."""
    # Try exact match first
    if name in ENEMY_WARNINGS:
        return ENEMY_WARNINGS[name]
    # Fuzzy match (partial name)
    name_lower = name.lower()
    for key, val in ENEMY_WARNINGS.items():
        if key.lower() in name_lower or name_lower in key.lower():
            return val
    return None


def get_enemy_tactic(name: str) -> str | None:
    """Get full tactic for an enemy."""
    if name in ENEMY_TACTICS:
        return ENEMY_TACTICS[name]
    name_lower = name.lower()
    for key, val in ENEMY_TACTICS.items():
        if key.lower() in name_lower or name_lower in key.lower():
            return f"[{key}] {val}"
    return None


def get_card_tier(card_name: str, character: str = None) -> str | None:
    """Get card tier and note. Searches all characters if none specified."""
    chars = [character.upper()] if character else CARDS.keys()
    for char in chars:
        cards = CARDS.get(char, {})
        # Exact match
        if card_name in cards:
            return f"[{char}] {card_name}: {cards[card_name]}"
        # Case-insensitive match
        for name, info in cards.items():
            if name.lower() == card_name.lower():
                return f"[{char}] {name}: {info}"
    return None


def get_card_tiers_for_character(character: str) -> str:
    """Get full tier list for a character."""
    character = character.upper()
    cards = CARDS.get(character, {})
    if not cards:
        return f"Unknown character: {character}"

    tiers = {"S": [], "A": [], "B": [], "C": [], "D": []}
    for name, info in cards.items():
        tier = info.split("|")[0].strip()
        tiers.get(tier, []).append(f"{name}: {info}")

    lines = [f"=== {character} Card Tiers ==="]
    for tier in ["S", "A", "B", "C", "D"]:
        if tiers[tier]:
            lines.append(f"\n[{tier}-tier] ({len(tiers[tier])} cards)")
            for entry in tiers[tier]:
                lines.append(f"  {entry}")
    return "\n".join(lines)


def get_event_guide(name: str) -> str | None:
    """Get event decision guide."""
    if name in EVENTS:
        return f"[{name}] {EVENTS[name]}"
    name_lower = name.lower()
    for key, val in EVENTS.items():
        if key.lower() in name_lower or name_lower in key.lower():
            return f"[{key}] {val}"
    return None


def get_archetype_info(character: str, archetype: str = None) -> str:
    """Get archetype info for a character."""
    character = character.upper()
    archs = ARCHETYPES.get(character, {})
    if not archs:
        return f"Unknown character: {character}"

    if archetype:
        arch_lower = archetype.lower()
        for name, info in archs.items():
            if arch_lower in name.lower():
                return f"[{character}/{name}] {info}"
        return f"Unknown archetype: {archetype}"

    lines = [f"=== {character} Archetypes ==="]
    for name, info in archs.items():
        lines.append(f"[{name}] {info}")
    return "\n".join(lines)


def get_relic_info(name: str) -> str | None:
    """Get key relic info."""
    if name in KEY_RELICS:
        return f"[{name}] {KEY_RELICS[name]}"
    name_lower = name.lower()
    for key, val in KEY_RELICS.items():
        if key.lower() in name_lower or name_lower in key.lower():
            return f"[{key}] {val}"
    return None


def query(topic: str) -> str:
    """Main query function. Routes to appropriate knowledge source."""
    topic = topic.strip()
    topic_lower = topic.lower()

    # Enemy tactics
    if topic_lower.startswith("enemy ") or topic_lower.startswith("fight "):
        name = topic[6:].strip() if topic_lower.startswith("enemy ") else topic[6:].strip()
        tactic = get_enemy_tactic(name)
        if tactic:
            warning = get_enemy_warning(name)
            return (warning + "\n" + tactic) if warning else tactic
        return f"No tactic found for '{name}'. Try exact enemy name."

    # Card tier
    if topic_lower.startswith("card "):
        name = topic[5:].strip()
        result = get_card_tier(name)
        return result or f"Card '{name}' not found."

    # Character card tiers
    if topic_lower.startswith("cards "):
        char = topic[6:].strip()
        return get_card_tiers_for_character(char)

    # Event
    if topic_lower.startswith("event "):
        name = topic[6:].strip()
        result = get_event_guide(name)
        return result or f"Event '{name}' not found."

    # Archetype
    if topic_lower.startswith("arch ") or topic_lower.startswith("archetype "):
        parts = topic.split(maxsplit=2)
        char = parts[1] if len(parts) > 1 else ""
        arch = parts[2] if len(parts) > 2 else None
        return get_archetype_info(char, arch)

    # Relic
    if topic_lower.startswith("relic "):
        name = topic[6:].strip()
        result = get_relic_info(name)
        return result or f"Relic '{name}' not found."

    # Character overview
    for char in ["ironclad", "silent", "defect", "watcher"]:
        if topic_lower == char or topic_lower == f"char {char}":
            return get_card_tiers_for_character(char)

    # Strategy topics (fallback to server_lite _KB)
    return f"Topic not found: '{topic}'. Try: enemy/card/cards/event/arch/relic <name>, or character name."
