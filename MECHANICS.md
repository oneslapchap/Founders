# Crumb Island settlements

On Mac, open **Start.command**, select SmolLM or a GPT experiment, then enter the total years. Each new experiment begins with two villagers each in Red, Blue and Gold. Playback ends at the requested year or extinction. The models choose actions each morning. You control the replay camera.

Tap a villager or their name on the map for a **5× follow camera**. Use **C** or the camera menu to switch villagers. Scroll vertically, pinch, or use **+** and **−** to zoom up to **10×** while following. Drag the map or click the minimap to return to free movement. **Home** recenters the island and **Shift + arrows** pans. Open a sidebar card for the villager’s decisions or a flag for stock, leadership, buildings and agreements.

New experiments run 12 turns per year. **Next month** advances one turn. Annual events keep their calendar schedules. Births take 12 months and villagers age on their own birthdays. Winter covers December through February, spring runs from March through May, summer runs from June through August and autumn runs from September through November. Every completed month is saved, including partial years.

## Watching the island

Double-click **Watch-3D.command** on Mac or run `python3 showcase.py` for a scripted 125-year demonstration. On Windows use `py -3 showcase.py`. The demo keeps its original annual timeline for quick viewing. It starts with two villagers each in Red, Blue and Gold, uses no model calls and writes to `runs/showcase/`. The 3D view uses WebGL 2 with an orthographic camera. Browsers without WebGL 2 fall back to the original flat view.

Use **Q / E** to orbit, **B** to play the next battle, **Space** to play or pause and **F** to enter film mode. In the default camera the view moves closer as armies assemble. Manual navigation takes priority. **Home** restores the automatic camera.

Watch for drifting spring petals, summer fireflies, autumn leaves, river ripples, and winter snow. Construction kicks up dust. Battles throw sparks and festivals and age changes launch fireworks. Trains leave steam and planes leave wingtip trails. These effects follow the playhead when paused or scrubbed.

### Director, chapters and close-ups

The director is on by default. It frames the leading event of each turn and displays a short account of what happened. **Chapters** also indexes events that share the same turn. Select **Play highlights** to skip routine turns and space out repeats of the same kind of event. Select **All years** for normal playback. **N** jumps to the next highlight. **D** toggles the director.

**Read aloud** uses a local English voice if the browser provides one. Spoken narration pauses above 1.5×. Captions are drawn from the replay and work without a voice. Try years 17, 20, 25, 30, 34, 54 and 63 of the scripted demo for disasters, political upheaval, exploration, siege warfare, a trial and an inheritance.

During generation, the terminal shows one tick per villager. New launcher experiments record an in-character line with each decision. Local villagers choose a contextual sentence. Codex villagers supply a sentence in their own words. The director occasionally shows one thought during a notable event or random close-up. At **2.5× or closer** in manual view, the followed villager or the villager nearest the center can show a thought for up to 2.55 seconds. **H** hides labels, bubbles and narration. Select a sidebar card for the full recorded line. Older recordings retain their original rules.

**Music** and **Effects** toggle independently. The offline soundtrack follows play and pause. Effects pause above 2× speed. **Newspaper** opens a monthly edition with clickable stories. **Historic map** lets you scrub across years to compare settlements, territory and infrastructure. In the scripted demo, try year 59 for a train and a flight.

## Town projects and food reserves

In monthly experiments, two or more healthy, free adults with at least 24 meals each can take rotating civic duties. Their combined stock must cover a year of meals for the settlement. A missed dinner suspends these assignments.

One worker chooses among affordable projects. The first road takes priority, then assignments rotate through transport, discovery, industry, community projects and defense. Another worker can supply timber when the town has fewer than six wood. Other adults with 36 or more meals can spend a turn helping neighbors or working on public needs. These assignments narrow the available choices. Villagers still choose the action and must pay the normal costs. Children, hungry villagers and emergency farming keep their usual rules.

The director gives different stories a turn before repeating the same event. Routine food sharing stays in the newspaper while the camera can follow another recorded action.

## Travel and friendships

The mainland has five times its earlier area. Rivers channel travelers through shallow fords. A three-wood river bridge shortens the well route and adds one well work. This is separate from the shared agricultural bridge between allies.

Each road costs two wood. Road crews connect the well, farms and forest in that order. Roads shorten the journey. A stable costs two wood and adds horses. Industrial settlements with stables can spend five wood on a garage for cars. Horses add one to connected farm and timber yields. Cars add two. A connected well gets one extra work on foot or horseback and two by car.

Industrial towns can build a station and a track to the central junction for three wood each. At 55 knowledge the Aviation age unlocks airports for six wood each. Rail needs two populated towns with stations and tracks. Flights need two populated towns with airports. Every three months a train delivers two timber and a plane delivers two meals to a hungry resident where those networks exist. Destinations rotate.

Neighbors rotate separately for each villager. March and September favor encounters with someone they resent. Well-stocked towns can send a worker to trade or socialize between construction jobs. Every other month, one experienced farmer, forester or builder at work can teach a local aged 12–17. Each lesson adds one skill point, up to three, and both villagers remember the lesson.

Befriending a neighbor or giving food creates a friendship. A friend with at least three meals can share one before dinner. Successful attacks, thefts and raids can break friendships and leave a grudge. Fighters prioritize eligible rivals they resent. A villager can forgive a neighbor. Open a villager card for names.

## Event timing

The current monthly rules start with the next full month of an existing village. A partially recorded month finishes with its original rules. Earlier history and existing treaty end dates are preserved. Annual recordings and the scripted showcase use the original schedule.

New islands have five times the previous land area. The six founders share ten population slots in year one. One slot opens each year, reaching 309 in year 300 and stopping at 340. Expected births reserve slots. Through year 300, settlers fill vacancies up to two adults per faction when space permits. At year end up to six additional settlers join the smallest towns if the island is below roughly 80% of capacity. Each arrives at age 20 with nine meals. Both parents must still vote yes for a birth. Children of parents from different towns favor the smaller town when it has fewer than six residents. Adults able to farm reserve their turn for food at two meals or less.

Each August, eligible adults from at least two towns compete in a harvest fair, builders’ contest, timber race or archery tournament. Skill, current work and a seeded draw decide the winner. The winning town gets a cup and two timber.

Festivals have a 12-month cooldown. Large, well-supplied towns can assign an organizer and an explorer alongside the construction crew. Wolves can appear once every three years per settlement and raid twice a year if left unchecked. Elections appear in the newspaper even when voters keep the incumbent. War councils require eligible opponents and can end peacefully. The simulation never requires villagers to declare war.

## Settlement history

| System | What changes |
| --- | --- |
| Dynasties | Children inherit one parent's house. An eligible adult of the same house can inherit leadership when a chief dies or leaves. Elections can put a different house in power. |
| Revolutions | Hunger, trials, defeat, occupation and disasters raise unrest. Adults can rally against a chief. At six unrest a challenger can install a council or restore a chiefdom, ending occupation. Councils prioritize agriculture. |
| Exploration | Three wood launches a voyage. A second expedition establishes a colony on the discovered island. Every six months the colony sends two wood and two meals. |
| Ages | Rotating council slots encourage invention, research, festivals and temples when available. Invention adds four knowledge, research adds two, and construction or logging adds one. Bronze, Iron, Industrial and Aviation unlock at 6, 16, 32 and 55 knowledge. |
| Disasters | Every seven years a seeded eruption or tsunami damages an inhabited settlement. Walls limit destruction. Rebuilding a lost structure costs one wood. |
| Wildlife | Wolves raid livestock or steal stored food. Hunters can remove a wolf and bring home three meals. |
| Justice | Witnesses or guards can bring a thief to trial. Conviction brings restitution when possible and a two-year sentence. Prisoners can serve time or attempt escape. |
| Culture | Three wood funds a temple and establishes a local faith. Festivals redistribute food and lower unrest. |
| Sieges | Walls resist occupation. Catapults inflict extra wall damage and siege towers can bypass defenses. A successful conquest collects up to one wood per year during the occupation. |

## Armies and territory

Each June and December, a pair of settlements can convene war councils if each has at least two adults with positive health and two or more meals. Children stay home. Treaties block battles. Eligible pairs and the contested site rotate. Each eligible villager makes a separate formation vote alongside their regular job. The most votes decide the order. The first vote in villager ID order breaks ties.

| Order | Effect |
| --- | --- |
| Shield line | Counters a wedge |
| Wedge | Counters a flank |
| Flank | Counters a shield line |
| Peace | Stands down if both sides agree. Otherwise defends with a two-point bonus for a guard post |

Each soldier still standing after personal combat contributes two strength. A trained fighter or a veteran of three battles adds one. A formation counter adds three to the army. The stronger attacking army takes the fields, forest or ford. A defensive victory preserves ownership. The losing side takes two damage per soldier. In a draw both sides take one. Battles add to personal memories and settlement records.

In new games, eruptions and tsunamis can kill about one adult per 40 in the affected town. Defeats can cost the losing army a similar number of soldiers at most once every five years across the island. Towns with fewer than twelve adults are protected from these losses.

From year 40, an attacking army that wins in the Aviation Age with an airport automatically drops an atomic bomb if the defeated force has at least 24 soldiers. The strike replaces conventional battle losses and kills about a tenth of the defending town’s adults. The island then goes 40 years without another strike. Select a settlement flag to see its last deployment and victories.

## Growth, building and combat

New villages use household food reserves. Adults need at least four meals each and fewer than three living children under 18 each to vote on another birth. Two eligible adults who both vote yes contribute one meal each. Their child arrives one year later if either parent survives and can work at age 18. Growth depends on the votes and food supply. Older recordings retain their original timing.

A parent supporting children with two meals or fewer must spend the turn on food if able. The same applies to adults who missed dinner and have at most two meals left. Farming with low supplies includes gathering wild food. It brings in at least four meals, or five after missing dinner, even when drought ruins the crops. A working well raises this minimum by one when crops can grow.

Children with empty stores can receive spare food from a living parent even if they chose to wait. Parents eat first. Defeat can prevent farming, and two consecutive missed meals still cause starvation.

Each settlement starts with five trees. A tree normally yields two wood and regrows in four years. A garden cabin costs four wood and feeds one hungry child each night. Each settlement can build two cabins and a three-wood guard post.

Adults have four health. A basic attack deals two damage. A guard post reduces damage by one. Guards block attacks and group raids against their settlement and allies for the turn. Attacks resolve simultaneously. At zero health, a villager can lose a spare meal and spends the next turn recovering. Otherwise a turn without damage restores one health. Hunger and old age can still kill villagers.

## From village to city

Click a settlement flag to see its construction, bed count and residents. Each settlement has 20 permanent lots, with four reserved for services. A village becomes a town at five buildings and a city at twelve buildings including at least three different services. Each construction order uses one turn and draws on shared wood. New residents can still be born without a house.

| Building | Wood | Benefit |
| --- | ---: | --- |
| House | 2 | Three beds and one emergency meal every third turn |
| Townhouse | 4 | Six beds and two emergency meals every third turn, available in towns and cities |
| Bakery | 3 | Feeds one hungry resident per turn |
| Workshop | 4 | Adds one wood per tree |
| Clinic | 4 | Restores one extra health on turns without damage |
| School | 5 | Doubles job training progress |

Housing gives children priority. Build the first home to unlock services. Each service can be built once per settlement. Buildings and their effects persist across generations.

## Ten settlement mechanics

| Mechanic | Effect |
| --- | --- |
| Specialist jobs | Farm, chop, build the well or fight three times to gain one extra meal, wood, work or damage on future uses of that job. |
| Barter | Set aside two wood for three years. Another settlement can buy it for two meals. Unsold wood returns to storage. |
| Territory | The available flag rotates between fields, forest and ford. The side with the most claims takes it. Ties leave ownership unchanged. Each site adds one food, wood or well work respectively. |
| Diplomacy | Chiefs can agree to one year of peace or two years of mutual defense. Allied chiefs can each spend two wood on a permanent bridge that protects farming and adds one meal per harvest. |
| Seasons | Spring, summer, autumn and winter each take a quarter of every year. Years 4–9 of each ten-year well cycle bring summer drought or heat, autumn floods or winter frost. Ordinary crops need a well, irrigation or bridge during those years. Heat and frost reduce base yields without irrigation. Floods reduce timber by one. |
| Granaries | Three wood builds a store for up to twelve meals. It collects personal surpluses above five meals and feeds hungry residents. In June and December two or more teammates can raid an adult opponent outside a pact. Raiders take stored meals first. |
| Cattle | Taming costs one wood and one meal. Each pair produces a meal of milk daily and an unpaired cow produces milk on odd years. Herds with a pair add one calf every fifth year up to six cattle. |
| Research | Spend two wood per discovery. Axes improve timber yield, irrigation protects and improves harvests, and masonry reduces attack damage by one, down to a minimum of one. |
| Elections | In June of odd-numbered years, settlements with multiple adults vote among up to four candidates. Ties favor the incumbent. Matching the chief's previous specialist job gives other residents a bonus. |
| Migration | Adults with low food, missed meals or recent injuries can join another settlement. Those with a fellow resident can also found a third settlement, Gold. They keep personal food and skills. |
