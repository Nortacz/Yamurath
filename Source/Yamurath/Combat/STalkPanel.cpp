#include "Combat/STalkPanel.h"
#include "Combat/KeyBindings.h"
#include "Combat/Language.h"
#include "Combat/ItemBonus.h"
#include "Combat/MetinStyle.h"
#include "Combat/QuestRow.h"
#include "CombatPlayerController.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/SBoxPanel.h"
#include "World/Smith.h"

void STalkPanel::Construct(const FArguments& InArgs, ACombatPlayerController* InOwner, ASmith* InPerson)
{
	Owner = InOwner;
	Person = InPerson;

	const TWeakObjectPtr<ACombatPlayerController> Weak = InOwner;
	ChildSlot
	[
		// okno je nakreslene pro Full HD a na jinem rozliseni zabere stejnou cast obrazovky
		SNew(SDPIScaler).DPIScale_Lambda([Weak]()
		{
			FVector2D Size(1920.0, 1080.0);
			if (Weak.IsValid() && Weak->GetWorld() && Weak->GetWorld()->GetGameViewport())
			{
				Weak->GetWorld()->GetGameViewport()->GetViewportSize(Size);
			}
			return FMath::Max(0.4f, static_cast<float>(Size.Y) / 1080.0f);
		})
		[
			SNew(SBox).HAlign(HAlign_Center).VAlign(InPerson ? VAlign_Bottom : VAlign_Center).Padding(FMargin(0.0f, 0.0f, 0.0f, InPerson ? 150.0f : 60.0f))
			[
				SAssignNew(Frame, SBox).WidthOverride(780.0f)
			]
		]
	];
	Refresh();
}

STalkPanel::~STalkPanel()
{
	if (Person.IsValid())
	{
		Person->Say(NAME_None);
	}
}

void STalkPanel::AddLine(const FString& String, int32 Size, const FLinearColor& Color, float Gap, const TCHAR* Style)
{
	const TSharedRef<STextBlock> Line = MetinStyle::Text(Tr(String), Size, Color, Style);
	Line->SetAutoWrapText(true);
	List->AddSlot().AutoHeight().Padding(0.0f, Gap, 0.0f, 0.0f)[Line];
}

void STalkPanel::Refresh()
{
	if (!Owner.IsValid())
	{
		return;
	}
	List = SNew(SVerticalBox);
	FirstButton.Reset();
	FirstAction = nullptr;
	const TWeakObjectPtr<ACombatPlayerController> Weak = Owner;
	const bool bTalk = Person.IsValid();
	bTalk ? ShowTalk() : ShowJournal();
	Frame->SetContent(MetinStyle::Window(Tr(bTalk ? Person->Title.ToString() : FString(TEXT("Deník úkolů"))), List.ToSharedRef(), [Weak]()
	{
		if (Weak.IsValid())
		{
			Weak->CloseTalk();
		}
	}));
}

void STalkPanel::ShowTalk()
{
	const TWeakObjectPtr<ACombatPlayerController> Weak = Owner;
	const FName Quest = Owner->GetQuestOf(Person.Get());
	const FQuestRow* Row = Owner->FindQuest(Quest);
	const EQuestState State = Owner->GetQuestState(Quest);
	const bool bOffer = State == EQuestState::Offered;
	const bool bThanks = State == EQuestState::Ready && (Row->Receiver.IsNone() ? Row->Giver : Row->Receiver) == Person->Id;
	const TSharedRef<SHorizontalBox> Buttons = SNew(SHorizontalBox);

	const FName Line(*(Row ? Quest.ToString() + (bOffer ? TEXT("_Nabidka") : bThanks ? TEXT("_Dik") : TEXT("_Cekani")) : Person->Id.ToString() + TEXT("_Pozdrav")));
	if (Spoken != Line)
	{
		Spoken = Line;
		Person->Say(Line);
	}

	auto Button = [this, &Buttons, Weak](const TCHAR* Czech, TFunction<void()> Action)
	{
		const FString Label = Tr(Czech);
		const bool bFirst = !FirstButton;
		TSharedPtr<SWidget> Made;
		Buttons->AddSlot().AutoWidth().Padding(0.0f, 0.0f, 12.0f, 0.0f)
		[
			SNew(SBox).MinDesiredWidth(210.0f).HeightOverride(44.0f)
			[
				SAssignNew(Made, SButton).ButtonStyle(MetinStyle::ButtonStyle()).IsFocusable(false).HAlign(HAlign_Center).VAlign(VAlign_Center).ContentPadding(FMargin(16.0f, 0.0f))
				.OnClicked_Lambda([Weak, Action]()
				{
					if (Weak.IsValid())
					{
						Action();
					}
					return FReply::Handled();
				})
				[
					MetinStyle::Text(bFirst ? FString::Printf(TEXT("%s  (%s)"), *Label, *KeyBindings::GetName(EGameKey::Use)) : Label, 14, FLinearColor(1.0f, 0.86f, 0.55f))
				]
			]
		];
		if (bFirst)
		{
			FirstButton = Made;
			FirstAction = Action;
		}
	};

	if (!Row)
	{
		AddLine(Person->Greeting.ToString(), 14, MetinStyle::Pale, 8.0f);
	}
	else
	{
		AddLine(Row->Title.ToString(), 14, FLinearColor(1.0f, 0.55f, 0.3f), 2.0f, TEXT("Bold"));
		AddLine((bOffer ? Row->Offer : bThanks ? Row->Thanks : Row->Waiting).ToString(), 14, MetinStyle::Pale, 8.0f);
		AddLine(Tr(TEXT("Úkol:  {0}"), { Owner->DescribeQuest(Quest) }), 13, FLinearColor(0.75f, 0.9f, 1.0f), 12.0f, TEXT("Bold"));

		FString Reward = Tr(TEXT("Odměna:  {0} zkušeností,  {1} Yang"), { Owner->GetQuestXP(*Row), Owner->GetQuestYang(*Row) });
		if (!Row->Item.IsNone())
		{
			Reward += TEXT(",  ") + Owner->GetItemName(Row->Item) + (Row->ItemBonuses > 0 ? FString::Printf(TEXT(" (%s)"), *FBonusList::GetRarity(Row->ItemBonuses).ToLower()) : FString());
		}
		AddLine(Reward, 13, MetinStyle::Gold, 3.0f, TEXT("Bold"));
	}

	if (bOffer)
	{
		Button(TEXT("Přijmout úkol"), [Weak, Quest]() { Weak->AcceptQuest(Quest); });
	}
	else if (bThanks)
	{
		Button(TEXT("Vzít odměnu"), [Weak, Quest]() { Weak->FinishQuest(Quest); });
	}
	if (Person->bForge)
	{
		Button(TEXT("Kovárna a lektvary"), [Weak]() { Weak->OpenForge(); });
	}
	Button(TEXT("Odejít"), [Weak]() { Weak->CloseTalk(); });
	List->AddSlot().AutoHeight().Padding(0.0f, 16.0f, 0.0f, 0.0f)[Buttons];
}

void STalkPanel::ShowJournal()
{
	for (const TPair<FName, int32>& Quest : Owner->GetActiveQuests())
	{
		if (const FQuestRow* Row = Owner->FindQuest(Quest.Key))
		{
			AddLine(Row->Title.ToString(), 15, FLinearColor(1.0f, 0.55f, 0.3f), 14.0f, TEXT("Bold"));
			AddLine(Owner->DescribeQuest(Quest.Key), 13, FLinearColor(0.75f, 0.9f, 1.0f), 2.0f, TEXT("Bold"));
			AddLine(Row->Waiting.ToString(), 12, MetinStyle::Pale, 2.0f);
		}
	}
	if (Owner->GetActiveQuests().IsEmpty())
	{
		AddLine(TEXT("Teď nemáš žádný úkol. Lidé, kteří ti nějaký dají, mají nad hlavou vykřičník."), 14, MetinStyle::Pale, 12.0f);
	}

	FString Waiting;
	for (TActorIterator<ASmith> It(Owner->GetWorld()); It; ++It)
	{
		if (Owner->GetQuestState(Owner->GetQuestOf(*It)) == EQuestState::Offered)
		{
			Waiting += (Waiting.IsEmpty() ? TEXT("") : TEXT(",  ")) + Tr(It->Title);
		}
	}
	if (!Waiting.IsEmpty())
	{
		AddLine(Tr(TEXT("Úkol pro tebe má:  {0}"), { Waiting }), 13, MetinStyle::Gold, 18.0f);
	}
	AddLine(Tr(TEXT("Klávesa {0} deník zavře."), { KeyBindings::GetName(EGameKey::Journal) }), 11, FLinearColor(0.6f, 0.55f, 0.48f), 14.0f);
}

void STalkPanel::Confirm()
{
	if (Person.IsValid() && FirstAction)
	{
		// akce okno prekresli a tim prepise i FirstAction
		const TFunction<void()> Action = FirstAction;
		Action();
	}
}

FVector2D STalkPanel::GetButtonCenter() const
{
	return FirstButton ? FVector2D(FirstButton->GetTickSpaceGeometry().GetAbsolutePositionAtCoordinates(FVector2f(0.5f, 0.5f))) : FVector2D::ZeroVector;
}
