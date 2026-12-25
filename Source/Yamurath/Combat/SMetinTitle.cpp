#include "Combat/SMetinTitle.h"
#include "Combat/Language.h"
#include "Combat/MetinStyle.h"
#include "Combat/StatsComponent.h"
#include "CombatCharacter.h"
#include "CombatGameMode.h"
#include "CombatPlayerController.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Colors/SComplexGradient.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SEditableTextBox.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

void SMetinTitle::Construct(const FArguments& InArgs, ACombatPlayerController* InOwner)
{
	Owner = InOwner;
	const ACombatGameMode* Mode = InOwner->GetWorld()->GetAuthGameMode<ACombatGameMode>();
	if (UTexture2D* Texture = Mode ? Mode->Logo.Get() : nullptr)
	{
		Logo.SetResourceObject(Texture);
		Logo.SetImageSize(FVector2D(Texture->GetSizeX(), Texture->GetSizeY()) * 0.9);
	}

	ChildSlot
	[
		// kreslene pro Full HD, na jinem rozliseni zabere stejnou cast obrazovky
		SNew(SDPIScaler).DPIScale_Lambda([this]() { return MetinStyle::GetScale(Owner.IsValid() ? Owner->GetWorld() : nullptr); })[ SAssignNew(Page, SBox) ]
	];

	ShowMenu();
}

void SMetinTitle::Refresh()
{
	bCharacters ? ShowCharacters() : ShowMenu();
}

TSharedRef<SWidget> SMetinTitle::MakeButton(FName Spot, const FString& Text, TFunction<void()> Action, bool bMain, int32 Size)
{
	const TSharedRef<SWidget> Button = MetinStyle::Button(Text, [this, Action]()
	{
		if (Owner.IsValid())
		{
			Action();
		}
	}, bMain, Size);
	Spots.Add(Spot, Button);
	return Button;
}

void SMetinTitle::ShowMenu()
{
	bCharacters = false;
	Spots.Reset();
	const TSharedRef<SVerticalBox> List = SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left).Padding(0.0f, 0.0f, 0.0f, 24.0f)[ SNew(SImage).Image(&Logo) ];

	auto AddButton = [this, &List](FName Spot, const TCHAR* Text, bool bMain, TFunction<void()> Action)
	{
		List->AddSlot().AutoHeight().HAlign(HAlign_Left).Padding(46.0f, 6.0f)[ SNew(SBox).WidthOverride(360.0f).HeightOverride(54.0f)[ MakeButton(Spot, Tr(Text), Action, bMain, 18) ] ];
	};
	AddButton("Hrat", TEXT("Hrát"), true, [this]() { Owner->ShowCharacters(true); ShowCharacters(); });
	AddButton("Nastaveni", TEXT("Nastavení"), false, [this]() { Owner->ToggleMenu(); });
	AddButton("Ukoncit", TEXT("Ukončit"), false, [this]() { UKismetSystemLibrary::QuitGame(Owner.Get(), Owner.Get(), EQuitPreference::Quit, false); });

	Page->SetContent(SNew(SOverlay)
		+ SOverlay::Slot()
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(0.62f)
			[
				SNew(SComplexGradient).Orientation(Orient_Vertical).HasAlphaBackground(false)
				.GradientColors(TArray<FLinearColor>{ FLinearColor(0.004f, 0.003f, 0.006f, 0.9f), FLinearColor(0.004f, 0.003f, 0.006f, 0.55f), FLinearColor(0.004f, 0.003f, 0.006f, 0.0f) })
			]
			+ SHorizontalBox::Slot().FillWidth(0.38f)
		]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(70.0f, 0.0f, 0.0f, 20.0f)[ List ]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(116.0f, 0.0f, 0.0f, 28.0f)[ MetinStyle::Text(TEXT("by Jakub Linart"), 13, MetinStyle::Pale, TEXT("Regular")) ]);
}

void SMetinTitle::Choose(int32 Slot)
{
	bDeleting = false;
	Owner->ChooseCharacter(Slot);
	ShowCharacters();
}

/** Portret, zvoleny nebo pod mysi je barevny a sviti */
static const FButtonStyle* PortraitStyle(bool bUsed, bool bChosen)
{
	static const FButtonStyle Styles[] = {
		MetinStyle::MakeButtonStyle(TEXT("PortretVolny"), TEXT("PortretVolnyVybrany"), TEXT("PortretVolnyVybrany"), 0.0f),
		MetinStyle::MakeButtonStyle(TEXT("PortretVolnyVybrany"), TEXT("PortretVolnyVybrany"), TEXT("PortretVolnyVybrany"), 0.0f),
		MetinStyle::MakeButtonStyle(TEXT("Portret"), TEXT("PortretVybrany"), TEXT("PortretVybrany"), 0.0f),
		MetinStyle::MakeButtonStyle(TEXT("PortretVybrany"), TEXT("PortretVybrany"), TEXT("PortretVybrany"), 0.0f) };
	return &Styles[(bUsed ? 2 : 0) + (bChosen ? 1 : 0)];
}

static FString NameOf(const ACombatPlayerController::FCharacterInfo& Info)
{
	return Info.Level < 0 ? Tr(TEXT("Soubor nejde přečíst")) : Info.Level == 0 ? Tr(TEXT("Volné místo")) : Info.Name.IsEmpty() ? Tr(TEXT("Válečník")) : Info.Name;
}

void SMetinTitle::ShowCharacters()
{
	bCharacters = true;
	Spots.Reset();
	const int32 Chosen = Owner->GetChosenSlot();
	const ACombatPlayerController::FCharacterInfo Info = Owner->GetCharacter(Chosen);
	const FLinearColor Light(1.0f, 0.86f, 0.55f);

	const TSharedRef<SHorizontalBox> Portraits = SNew(SHorizontalBox);
	for (int32 Slot = 1; Slot <= ACombatPlayerController::MaxCharacters; ++Slot)
	{
		const ACombatPlayerController::FCharacterInfo Other = Owner->GetCharacter(Slot);
		const TSharedRef<SWidget> Button = SNew(SButton).IsFocusable(false).ButtonStyle(PortraitStyle(Other.Level != 0, Slot == Chosen)).ContentPadding(FMargin(0.0f))
			.HAlign(HAlign_Right).VAlign(VAlign_Bottom)
			.OnClicked_Lambda([this, Slot]()
			{
				if (Owner.IsValid())
				{
					Choose(Slot);
				}
				return FReply::Handled();
			})
			[
				SNew(SBox).Padding(FMargin(0.0f, 0.0f, 9.0f, 6.0f))[ MetinStyle::Text(Other.Level > 0 ? FString::Printf(TEXT("Lv %d"), Other.Level) : FString(), 12, Light) ]
			];
		const TSharedRef<STextBlock> Name = MetinStyle::Text(NameOf(Other), 11, Slot == Chosen ? Light : FLinearColor(0.62f, 0.56f, 0.47f));
		Name->SetJustification(ETextJustify::Center);
		Name->SetOverflowPolicy(ETextOverflowPolicy::Ellipsis);
		Portraits->AddSlot().AutoWidth().Padding(Slot > 1 ? 14.0f : 0.0f, 0.0f, 0.0f, 0.0f)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[ SNew(SBox).WidthOverride(112.0f).HeightOverride(112.0f)[ Button ] ]
			+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 3.0f, 0.0f, 0.0f)[ SNew(SBox).WidthOverride(112.0f)[ SNew(SBorder).BorderImage(MetinStyle::FieldBrush()).Padding(FMargin(5.0f, 4.0f))[ Name ] ] ]
		];
		Spots.Add(FName(*FString::Printf(TEXT("Misto%d"), Slot)), Button);
	}

	TSharedPtr<SEditableTextBox> Field;
	const TSharedRef<SWidget> Board = SNew(SBox).WidthOverride(490.0f)
	[
		MetinStyle::Window(NameOf(Info), Info.Level == 0 ? MakeCreation(Field) : MakeCharacter(Info.Level > 0), [this]()
		{
			if (Owner.IsValid())
			{
				LeaveCharacters();
			}
		})
	];

	// sipky a jmenovka u nohou hrdiny, ten stoji v 63 % sirky obrazu, viz ACombatPlayerController::ShowCharacters
	auto MakeArrow = [this, Chosen](FName Spot, int32 Step)
	{
		static const FButtonStyle Styles[] = {
			MetinStyle::MakeButtonStyle(TEXT("Vlevo"), TEXT("VlevoMys"), TEXT("VlevoMys"), 0.0f), MetinStyle::MakeButtonStyle(TEXT("Vpravo"), TEXT("VpravoMys"), TEXT("VpravoMys"), 0.0f) };
		const TSharedRef<SWidget> Button = SNew(SButton).IsFocusable(false).ButtonStyle(&Styles[Step > 0]).OnClicked_Lambda([this, Chosen, Step]()
		{
			if (Owner.IsValid())
			{
				constexpr int32 Count = ACombatPlayerController::MaxCharacters;
				Choose((Chosen - 1 + Step + Count) % Count + 1);
			}
			return FReply::Handled();
		});
		Spots.Add(Spot, Button);
		return SNew(SBox).WidthOverride(72.0f).HeightOverride(72.0f)[ Button ];
	};
	const TSharedRef<SWidget> Feet = SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[ MakeArrow("Vlevo", -1) ]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(16.0f, 0.0f)
		[
			SNew(SBox).WidthOverride(300.0f).HeightOverride(40.0f)
			[
				SNew(SBorder).BorderImage(MetinStyle::TitleBrush()).HAlign(HAlign_Center).VAlign(VAlign_Center)[ MetinStyle::Text(NameOf(Info), 16, Light) ]
			]
		]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[ MakeArrow("Vpravo", 1) ];

	const TSharedRef<SOverlay> Screen = SNew(SOverlay)
		+ SOverlay::Slot().VAlign(VAlign_Top)
		[
			SNew(SBox).HeightOverride(40.0f)
			[
				SNew(SBorder).BorderImage(MetinStyle::TitleBrush()).HAlign(HAlign_Center).VAlign(VAlign_Center)[ MetinStyle::Text(Tr(TEXT("Výběr postavy")), 18, Light) ]
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(90.0f, 40.0f, 0.0f, 0.0f)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 14.0f)[ Portraits ]
			+ SVerticalBox::Slot().AutoHeight()[ Board ]
		]
		+ SOverlay::Slot().VAlign(VAlign_Bottom).Padding(0.0f, 0.0f, 0.0f, 22.0f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(0.26f)
			+ SHorizontalBox::Slot().FillWidth(0.74f).HAlign(HAlign_Center)[ Feet ]
		];

	if (bDeleting)
	{
		const TSharedRef<STextBlock> Question = MetinStyle::Text(Tr(TEXT("Opravdu chceš navždy smazat postavu {0}?\nVrátit to už nepůjde."), { NameOf(Info) }), 15, MetinStyle::Pale, TEXT("Regular"));
		Question->SetJustification(ETextJustify::Center);
		Screen->AddSlot()
		[
			// zatemneni pres celou obrazovku nepusti klik na tlacitka pod okenkem
			SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush")).BorderBackgroundColor(FLinearColor(0.0f, 0.0f, 0.0f, 0.6f)).HAlign(HAlign_Center).VAlign(VAlign_Center)
			[
				MetinStyle::Window(Tr(TEXT("Smazat postavu")), SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(20.0f, 14.0f, 20.0f, 24.0f)[ Question ]
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().AutoWidth().Padding(6.0f, 0.0f)[ SNew(SBox).WidthOverride(210.0f).HeightOverride(48.0f)[ MakeButton("SmazatAno", Tr(TEXT("Ano, smazat")), [this, Chosen]() { Owner->DeleteCharacter(Chosen); Choose(Chosen); }, true) ] ]
						+ SHorizontalBox::Slot().AutoWidth().Padding(6.0f, 0.0f)[ SNew(SBox).WidthOverride(210.0f).HeightOverride(48.0f)[ MakeButton("SmazatNe", Tr(TEXT("Ne, nechat")), [this]() { bDeleting = false; ShowCharacters(); }) ] ]
					])
			]
		];
	}

	Page->SetContent(Screen);
	if (Field)
	{
		FSlateApplication::Get().SetKeyboardFocus(Field, EFocusCause::SetDirectly);
	}
}

void SMetinTitle::LeaveCharacters()
{
	bDeleting = false;
	Owner->ShowCharacters(false);
	ShowMenu();
}

TSharedRef<SWidget> SMetinTitle::MakeCharacter(bool bReadable)
{
	const TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	auto Line = [&List](const TCHAR* Label, const FString& Value)
	{
		List->AddSlot().AutoHeight().Padding(0.0f, 2.0f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[ SNew(SBox).WidthOverride(170.0f)[ MetinStyle::Text(Tr(Label), 13, MetinStyle::Pale, TEXT("Regular")) ] ]
			+ SHorizontalBox::Slot().FillWidth(1.0f)
			[
				SNew(SBorder).BorderImage(MetinStyle::FieldBrush()).HAlign(HAlign_Center).Padding(FMargin(10.0f, 6.0f))[ MetinStyle::Text(Value, 13, FLinearColor(1.0f, 0.93f, 0.8f)) ]
			]
		];
	};

	const ACombatCharacter* Hero = Owner->GetPawn<ACombatCharacter>();
	if (bReadable && Hero)
	{
		const UStatsComponent* Stats = Hero->GetStats();
		Line(TEXT("Level"), FString::FromInt(Owner->Level));
		Line(TEXT("Povolání"), Tr(TEXT("Válečník")));
		Line(TEXT("Zkušenosti"), FString::Printf(TEXT("%d / %d"), Owner->XP, Owner->GetXPToNextLevel()));
		Line(TEXT("Yangy"), FString::FromInt(Owner->Yang));
		Line(TEXT("Splněné úkoly"), FString::FromInt(Owner->DoneQuests.Num()));
		List->AddSlot().AutoHeight().Padding(0.0f, 9.0f)[ SNew(SImage).Image(MetinStyle::RuleBrush()) ];
		Line(TEXT("Život"), FString::FromInt(FMath::RoundToInt(Stats->MaxHP)));
		Line(TEXT("Mana"), FString::FromInt(FMath::RoundToInt(Stats->MaxMP)));
		Line(TEXT("Útok"), FString::FromInt(FMath::RoundToInt(Stats->Attack + Hero->GetWeapon().Damage)));
		Line(TEXT("Obrana"), FString::Printf(TEXT("%.1f"), Stats->Defense));
		List->AddSlot().AutoHeight().Padding(0.0f, 16.0f, 0.0f, 0.0f)[ SNew(SBox).HeightOverride(54.0f)[ MakeButton("Vstoupit", Tr(TEXT("Vstoupit do hry")), [this]() { Owner->StartGame(FString()); }, true, 18) ] ];
	}
	List->AddSlot().AutoHeight().Padding(0.0f, 8.0f, 0.0f, 0.0f)
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().FillWidth(1.0f).Padding(0.0f, 0.0f, 4.0f, 0.0f)[ SNew(SBox).HeightOverride(44.0f)[ MakeButton("Smazat", Tr(TEXT("Smazat postavu")), [this]() { bDeleting = true; ShowCharacters(); }) ] ]
		+ SHorizontalBox::Slot().FillWidth(1.0f).Padding(4.0f, 0.0f, 0.0f, 0.0f)[ SNew(SBox).HeightOverride(44.0f)[ MakeButton("Zpet", Tr(TEXT("Zpět")), [this]() { LeaveCharacters(); }) ] ]
	];
	return List;
}

TSharedRef<SWidget> SMetinTitle::MakeCreation(TSharedPtr<SEditableTextBox>& Field)
{
	static const FEditableTextBoxStyle Style = FEditableTextBoxStyle(FCoreStyle::Get().GetWidgetStyle<FEditableTextBoxStyle>("NormalEditableTextBox"))
		.SetBackgroundImageNormal(*MetinStyle::FieldBrush()).SetBackgroundImageHovered(*MetinStyle::FieldBrush()).SetBackgroundImageFocused(*MetinStyle::FieldBrush())
		.SetForegroundColor(FLinearColor(1.0f, 0.93f, 0.8f)).SetFocusedForegroundColor(FLinearColor(1.0f, 0.93f, 0.8f))
		.SetPadding(FMargin(12.0f, 9.0f));

	NewName.Reset();
	const TSharedRef<STextBlock> Text = MetinStyle::Text(Tr(TEXT("Tady ještě nikdo není. Pojmenuj svého válečníka a vydej se s ním do světa.")), 13, MetinStyle::Pale, TEXT("Regular"));
	Text->SetAutoWrapText(true);
	const TSharedRef<SWidget> Create = MakeButton("Vytvorit", Tr(TEXT("Vytvořit postavu")), [this]() { Owner->StartGame(NewName); }, true, 18);
	Create->SetEnabled(TAttribute<bool>::CreateLambda([this]() { return !NewName.TrimStartAndEnd().IsEmpty(); }));

	const TSharedRef<SWidget> List = SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 4.0f, 0.0f, 16.0f)[ Text ]
		+ SVerticalBox::Slot().AutoHeight()
		[
			SAssignNew(Field, SEditableTextBox).Style(&Style)
			.Font(FCoreStyle::GetDefaultFontStyle("Regular", 16))
			.MaximumLength(16)
			.HintText(FText::FromString(Tr(TEXT("Jak se jmenuje tvůj válečník?"))))
			.OnTextChanged_Lambda([this](const FText& Typed) { NewName = Typed.ToString(); })
			.OnTextCommitted_Lambda([this](const FText&, ETextCommit::Type Commit) { if (Commit == ETextCommit::OnEnter && Owner.IsValid()) { Owner->StartGame(NewName); } })
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 16.0f, 0.0f, 0.0f)[ SNew(SBox).HeightOverride(54.0f)[ Create ] ]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 8.0f, 0.0f, 0.0f)[ SNew(SBox).HeightOverride(44.0f)[ MakeButton("Zpet", Tr(TEXT("Zpět")), [this]() { LeaveCharacters(); }) ] ];
	Spots.Add("Jmeno", Field);
	return List;
}

FVector2D SMetinTitle::GetCenter(FName Spot) const
{
	const TSharedPtr<SWidget>* Found = Spots.Find(Spot);
	return Found ? MetinStyle::GetCenter(*Found) : FVector2D::ZeroVector;
}
