"""Everything the PM can say, copied from docs/09-pm-messages.md. A test keeps them the same."""

from dataclasses import dataclass
from typing import Literal

from app.packs import CompanyName

Moment = Literal[
    "briefing",
    "twist",
    "bad_results",
    "good_results",
    "imwong",
    "coding_callout",
    "repair",
    "early_vote",
    "win",
    "loss",
    "missing_interns",
]


@dataclass(frozen=True)
class Line:
    text: str  # {names} is replaced by the missing interns. Can have more than one line
    moves_deadline: bool = False  # The next timer really is cut


LINES: dict[Moment, dict[CompanyName | Literal["shared"], tuple[Line, ...]]] = {
    "briefing": {
        "geronimos": (
            Line(
                "Welcome to Geronimos! We jump first and read the requirements later. We're "
                "building the future of pizza. The last team quit, but for unrelated reasons. The "
                "requirements are 100% final. I have already told the client it's done. No "
                "pressure, but there is a lot of dough riding on this."
            ),
            Line(
                "Welcome to Geronimos! Our app has one job: pizza in, money out. Last week it did "
                "that backwards. You have the full requirements, and I'd bet my lunch on it. My "
                "lunch is pizza. It's always pizza."
            ),
            Line(
                "Big day at Geronimos! The old system was a man named Gary with a notepad. Gary "
                "has retired, and he took the notepad. Please rebuild Gary."
            ),
            Line(
                "Welcome to the Geronimos tech team! I told the owner you're ten senior "
                "engineers, so please type loudly. The spec is final, the oven is on, and nobody "
                "is allowed to ask about the cheese budget."
            ),
        ),
        "mvideo": (
            Line(
                "Welcome to mvideo! We make chips. Not the snack, I asked on my first day. Demand "
                "is huge, supply is a rumour, and the launch is today. The requirements are "
                "final, which is a word I use a lot. Let's get this silicon rolling."
            ),
            Line(
                "Welcome to mvideo, where we turn rocks into money! Step one: find rocks. Step "
                "three: money. You're step two. The requirements are carved in stone, and the "
                "stone is also going in the oven."
            ),
            Line(
                "Gamers want our cards, AI companies want our cards, and my nephew wants one for "
                "free. We have made zero cards. Let's fix that by lunch!"
            ),
            Line(
                "Welcome to mvideo! Our last chip was so fast that nobody saw it work. This time "
                "we need proof. The spec is one page because the printer ran out of green."
            ),
        ),
        "blaute": (
            Line(
                "Welcome to blaute! Our AI will change the world, right after you finish it. "
                "We're going public soon, so please make the numbers go up. Try not to write too "
                "much code yourself, that's very last year. Requirements are final. IPO is coming."
            ),
            Line(
                "Welcome to blaute! We're an AI safety company, which means the AI is safe and "
                "your weekend isn't. Investors arrive at noon. Look busy, or look like a chart "
                "going up."
            ),
            Line(
                "Good morning, blaute! We've spent four billion on computers and eleven dollars "
                "on chairs, so please share. Once P = NP is solved, we IPO. I've given it the "
                "afternoon."
            ),
            Line(
                "Welcome to blaute, where every problem is a prompt! closeai has smarter "
                "engineers, so step one is to take theirs. Step two is IPO. There is no step "
                "three, but there is a yacht."
            ),
        ),
    },
    "twist": {
        "shared": (
            Line("oh, forgot to mention..."),
            Line("Tiny change! Basically nothing! You may want to sit down."),
            Line("The client had a dream last night, and now it's a requirement."),
            Line("Legal says we have to do this. I didn't ask why."),
            Line("I promised this in a meeting three weeks ago. Surprise!"),
        ),
        "geronimos": (
            Line("The chef has feelings about numbers now."),
            Line("Someone keeps calling us, asking for some guy named Stilton. I don't know him!"),
            Line("The owner's horoscope mentioned pizza, so we're making a change."),
            Line("A customer left a one-star review, and it's now a feature request."),
            Line("I found the second page of the requirements. It was under a calzone."),
            Line("Gary called from retirement. He says we forgot something."),
        ),
        "mvideo": (
            Line("Marketing already printed the boxes, so this is true now."),
            Line("Can someone from finance check the system for bugs? My paycheck says $1."),
            Line(
                "I've come up with the most innovative name for our next chip. You will NEVER "
                "guess it! ...What? How did you know it starts with 60?"
            ),
            Line("The factory read the spec upside down, and honestly, it's better this way."),
            Line("Good news: we fixed the overheating. Bad news: by changing what 'hot' means."),
            Line("The CEO said it on stage, so now we have to build it."),
        ),
        "blaute": (
            Line("The AI wrote a new requirement. We're not sure how to say no to it."),
            Line(
                "Our lawyers, our investors and our chatbot all agree on this. That has never "
                "happened before."
            ),
            Line("closeai announced this an hour ago, so we invented it yesterday."),
            Line("I asked for a small change and the slide deck got bigger."),
        ),
    },
    "bad_results": {
        "shared": (
            Line("I don't know what red means, but there's a lot of it."),
            Line("Is it meant to do that? Please say it's meant to do that."),
            Line("Good news: the tests ran. That's the end of the good news."),
            Line("I've seen better pass rates at my driving test. I've had six."),
        ),
        "geronimos": (
            Line("This code is half-baked, and I'm being generous."),
            Line("We kneaded those tests to pass."),
            Line("The client ordered one pizza and got charged for a boat."),
            Line("Our quality is looking a bit thin crust."),
        ),
        "mvideo": (
            Line(
                "uhhh are we sure nobody is singaporean here???\nHR has asked me to stop asking "
                "that."
            ),
            Line("We asked for chips and got crumbs."),
            Line("The only thing overheating is me."),
            Line("Who keeps melting the good rocks?"),
            Line("This is a real low-power performance."),
            Line("Our fans are leaving. The cooling ones too."),
        ),
        "blaute": (
            Line("closeai stole our code, read it, and sent it back."),
            Line("imwong gave this code 10 out of 10. That's how I knew we were in trouble."),
            Line("We don't say 'bug' near the investors. We say 'emergent behaviour'."),
            Line("I asked the AI to explain this code. It asked for a lawyer."),
            Line(
                "The investors saw the test results. They want their chairs back. We are sitting "
                "on them."
            ),
            Line("IPO now stands for I'm Panicking Openly."),
        ),
    },
    "good_results": {
        "shared": (
            Line("Green! I love green! What does it mean?"),
            Line("Amazing work. I'll tell everyone I did it."),
            Line(
                "This is going so well that I've moved the deadline closer.",
                moves_deadline=True,
            ),
            Line("Cant wait to update my linkedin"),
        ),
        "geronimos": (
            Line("Now that's what I call a supreme effort."),
            Line("You're on a roll. A garlic one."),
        ),
        "mvideo": (
            Line("You've all got a chip on your shoulder, and it works!"),
            Line("Transistor-ific work, team."),
        ),
        "blaute": (
            Line("The stock isn't even public yet and it's going up."),
            Line("Great work. Or great prompting. I don't need to know."),
        ),
    },
    "imwong": {
        "shared": (
            Line("We've bought you an AI! It cost more than all of you. Please use it."),
            Line(
                "Stuck? Ask imwong. It has never once said 'I don't know', so it must know "
                "everything."
            ),
        ),
        "blaute": (
            Line("Why are you still typing? imwong types for free. Do less!"),
            Line("This problem is NP-hard, so please take an extra minute."),
            Line("We proved P = NP this morning. imwong did it. Nobody has checked."),
            Line("P = NP is easy. Just cancel the P, so N = 1. Ship it."),
            Line("P = NP here stands for 'Prompting = No Problem'."),
            Line(
                "If you can check it quickly, imwong can write it quickly. That's maths. Probably."
            ),
            Line("Less thinking, more accepting. We have an IPO to get to."),
        ),
    },
    "coding_callout": {
        "blaute": (
            Line("IPO: I Prompt Only."),
            Line("IPO: Interns Pay Off. Not you, sorry. The other company's."),
            Line("We go public on Friday. Our bugs went public on Monday."),
            Line("I've been practising my bell-ringing."),
            Line("Our valuation is based on vibes, and the vibes are excellent."),
        ),
    },
    "repair": {
        "shared": (
            Line("Their desk is empty and their code is yours. Group project!"),
            Line("All hands on deck! Please don't all press the same key."),
            Line("Last chance to fix it before I demo it live. I'm already on stage."),
        ),
    },
    "early_vote": {
        "shared": (
            Line("Change of plan! We're skipping straight to the pointing part of the meeting."),
        ),
    },
    "win": {
        "geronimos": (
            Line("You delivered, and in under 30 minutes!"),
            Line("That was grate work. Extra cheese for everyone."),
            Line("The client says it's the best code they've ever tasted."),
            Line("Team lunch tomorrow, pizzas on the client"),
        ),
        "mvideo": (
            Line("You really chipped in. Every last one of you. Well, almost."),
            Line("Sales are up, temperatures are down, and I've bought a shiny jacket."),
            Line("The chips are down! In price. On purpose this time!"),
        ),
        "blaute": (
            Line("We rang the bell! IPO: Interns Pulled it Off!"),
            Line("We're all rich! On paper. The paper is mine."),
            Line("The flower blooms! imwong would like to take full credit."),
        ),
    },
    "loss": {
        "geronimos": (
            Line(
                "Congrats, yall have a new job: pizza delivery! The shop sold all its stock for 4 "
                "cents because of our code."
            ),
            Line(
                "The good news is you're all still in the pizza business. The bad news is your "
                "uniform has a hat."
            ),
            Line("We gave away 9,000 free pizzas. The customers love us. The bank doesn't."),
            Line("The shop is now a salad bar. I hope you're happy."),
            Line("You wanted a slice of the profits. There was one slice. It's gone."),
        ),
        "mvideo": (
            Line("We shipped 40,000 chips with no fans. We have no fans either now."),
            Line("The launch demo caught fire. The audience thought it was ray tracing."),
            Line("Our flagship card runs at 3 frames a minute. The game was Solitaire."),
            Line("We melted the wrong rocks. The museum would like them back."),
            Line("Our chips are now sold as very expensive coasters."),
        ),
        "blaute": (
            Line("Turns out P does not equal NP. It equals Pretty much Nothing Passed."),
            Line("IPO update: It's Pretty Over."),
            Line("closeai poached our engineers back. They took the beanbags too."),
            Line(
                "The AI answered every investor question with 'great question!'. They did not "
                "feel great."
            ),
            Line("We raised nine billion and burned it before lunch. Lunch was also expensive."),
            Line("Our flower has wilted."),
        ),
    },
    "missing_interns": {
        "shared": (
            Line(
                "It was late, but I'm sure if {names} had stayed with us, we would have done it "
                "faster. They were such hard workers."
            ),
            Line("I saved {names} a slice of cake. Then I ate it."),
        ),
    },
}
