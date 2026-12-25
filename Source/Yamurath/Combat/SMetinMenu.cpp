#include "Combat/SMetinMenu.h"
#include "Algo/BinarySearch.h"
#include "Combat/KeyBindings.h"
#include "Combat/Language.h"
#include "Combat/MetinStyle.h"
#include "CombatGameMode.h"
#include "CombatPlayerController.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/ConfigUtilities.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/SBoxPanel.h"

/** Celkova kvalita enginu a rozliseni, ve kterem se pocita obraz (zbytek dopocita zvetseni) */
static constexpr int32 QualityLevels[] = { 0, 1, 3, 4 };
static constexpr float QualityResolution[] = { 67.0f, 77.0f, 85.0f, 100.0f };

/** Engine zna jen pet urovni; Extrem je Ultra a k ni sekce [Extrem@1] z DefaultScalability.ini, [Extrem@0] ji vrati */
static constexpr int32 ExtremeQuality = UE_ARRAY_COUNT(QualityLevels);
static const TCHAR* ExtremeSection = TEXT("Yamurath.Grafika");

static void SaveGraphics(UGameUserSettings* Settings)
{
	Settings->ApplyNonResolutionSettings();
	Settings->SaveSettings();
	if (SMetinMenu::IsExtreme())
	{
		SMetinMenu::ApplyExtreme(true);
	}
}

bool SMetinMenu::IsExtreme()
{
	bool bExtreme = false;
	GConfig->GetBool(ExtremeSection, TEXT("bExtrem"), bExtreme, GGameUserSettingsIni);
	return bExtreme;
}

void SMetinMenu::ApplyExtreme(bool bExtreme)
{
	UE::ConfigUtilities::ApplyCVarSettingsFromIni(bExtreme ? TEXT("Extrem@1") : TEXT("Extrem@0"), *GScalabilityIni, ECVF_SetByScalability);
	const UGameUserSettings* Settings = UGameUserSettings::GetGameUserSettings();
	if (!bExtreme || !Settings)
	{
		return;
	}
	// dohled a stiny snizene hracem maji prednost, jejich skupina prepise hodnoty Extremu
	const TPair<const TCHAR*, int32> Chosen[] = { { TEXT("sg.ShadowQuality"), Settings->GetShadowQuality() }, { TEXT("sg.ViewDistanceQuality"), Settings->GetViewDistanceQuality() } };
	for (const TPair<const TCHAR*, int32>& Group : Chosen)
	{
		IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Group.Key);
		if (Variable && Group.Value < QualityLevels[ExtremeQuality - 1])
		{
			Variable->Set(Group.Value, ECVF_SetByScalability);
		}
	}
}

void SMetinMenu::ApplyQuality(int32 Quality)
{
	if (UGameUserSettings* Settings = UGameUserSettings::GetGameUserSettings())
	{
		const bool bExtreme = Quality == ExtremeQuality;
		const int32 Level = FMath::Min(Quality, ExtremeQuality - 1);
		if (IsExtreme() && !bExtreme)
		{
			ApplyExtreme(false);
		}
		GConfig->SetBool(ExtremeSection, TEXT("bExtrem"), bExtreme, GGameUserSettingsIni);
		Settings->SetOverallScalabilityLevel(QualityLevels[Level]);
		Settings->SetResolutionScaleValueEx(QualityResolution[Level]);
		SaveGraphics(Settings);
	}
}

void SMetinMenu::ApplyViewDistance(int32 Distance)
{
	if (UGameUserSettings* Settings = UGameUserSettings::GetGameUserSettings())
	{
		Settings->SetViewDistanceQuality(QualityLevels[Distance]);
		SaveGraphics(Settings);
	}
}

void SMetinMenu::ApplyShadows(int32 Shadows)
{
	if (UGameUserSettings* Settings = UGameUserSettings::GetGameUserSettings())
	{
		Settings->SetShadowQuality(QualityLevels[Shadows]);
		SaveGraphics(Settings);
	}
}

void SMetinMenu::Construct(const FArguments& InArgs, ACombatPlayerController* InOwner)
{
	Owner = InOwner;
	ChildSlot
	[
		SNew(SDPIScaler).DPIScale_Lambda([this]() { return MetinStyle::GetScale(Owner.IsValid() ? Owner->GetWorld() : nullptr); })
		[
			SAssignNew(Frame, SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)
		]
	];
	Refresh();
}

void SMetinMenu::Refresh()
{
	if (!Owner.IsValid())
	{
		return;
	}
	List = SNew(SVerticalBox);
	Spots.Reset();
	FString Title;
	switch (Page)
	{
	case EPage::Main: Title = Tr(TEXT("Nastavení")); ShowMain(); break;
	case EPage::Sound: Title = Tr(TEXT("Zvuk")); ShowSound(); break;
	case EPage::Graphics: Title = Tr(TEXT("Grafika")); ShowGraphics(); break;
	case EPage::Controls: Title = Tr(TEXT("Ovládání")); ShowControls(); break;
	case EPage::Language: Title = Tr(TEXT("Jazyk")); ShowLanguage(); break;
	}
	if (Page != EPage::Main)
	{
		AddButton("Zpet", Tr(TEXT("Zpět")), [this]() { Open(EPage::Main); });
	}
	Frame->SetContent(MetinStyle::Window(Title, List.ToSharedRef(), [this]() { if (Owner.IsValid()) { Owner->ToggleMenu(); } }));
}

void SMetinMenu::Open(EPage NewPage)
{
	Page = NewPage;
	Waiting = EGameKey::Count;
	Refresh();
}

void SMetinMenu::AddTitle(const FString& Text, int32 Size)
{
	List->AddSlot().AutoHeight().HAlign(HAlign_Center).Padding(0.0f, 4.0f, 0.0f, 8.0f)[ MetinStyle::Text(Text, Size, MetinStyle::Gold) ];
}

void SMetinMenu::AddButton(FName Spot, const FString& Text, TFunction<void()> Action)
{
	const TSharedRef<SWidget> Button = MetinStyle::Button(Text, Action);
	List->AddSlot().AutoHeight().HAlign(HAlign_Center).Padding(0.0f, 4.0f)[ SNew(SBox).WidthOverride(320.0f).HeightOverride(46.0f)[ Button ] ];
	Spots.Add(Spot, Button);
}

void SMetinMenu::AddChoice(FName Spot, std::initializer_list<const TCHAR*> Names, int32 Current, TFunction<void(int32)> Apply)
{
	const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	int32 Index = 0;
	for (const TCHAR* Name : Names)
	{
		// zvolena volba sviti
		const TSharedRef<SWidget> Button = MetinStyle::Button(Tr(Name), [this, Apply, Index]() { Apply(Index); Refresh(); }, Index == Current, 14);
		Row->AddSlot().AutoWidth().Padding(4.0f, 0.0f)[ SNew(SBox).WidthOverride(140.0f).HeightOverride(42.0f)[ Button ] ];
		Spots.Add(FName(Spot, ++Index), Button);
	}
	List->AddSlot().AutoHeight().HAlign(HAlign_Center).Padding(0.0f, 0.0f, 0.0f, 14.0f)[ Row ];
}

void SMetinMenu::ShowMain()
{
	AddButton("Zvuk", Tr(TEXT("Zvuk")), [this]() { Open(EPage::Sound); });
	AddButton("Grafika", Tr(TEXT("Grafika")), [this]() { Open(EPage::Graphics); });
	AddButton("Ovladani", Tr(TEXT("Ovládání")), [this]() { Open(EPage::Controls); });
	AddButton("Jazyk", Tr(TEXT("Jazyk")), [this]() { Open(EPage::Language); });
	List->AddSlot().AutoHeight().Padding(0.0f, 10.0f)[ SNew(SImage).Image(MetinStyle::RuleBrush()) ];

	// na uvodni obrazovce jeste neni co ukladat
	const bool bPlaying = !Owner->GetTitlePanel();
	AddButton("Zavrit", Tr(bPlaying ? TEXT("Pokračovat ve hře") : TEXT("Zpět")), [this]() { if (Owner.IsValid()) { Owner->ToggleMenu(); } });
	if (bPlaying)
	{
		AddButton("Postava", Tr(TEXT("Změnit postavu")), [this]() { if (Owner.IsValid()) { Owner->ReturnToTitle(); } });
		// postup se pri ukonceni ulozi sam
		AddButton("Ukoncit", Tr(TEXT("Uložit a ukončit hru")), [this]()
		{
			if (Owner.IsValid())
			{
				UKismetSystemLibrary::QuitGame(Owner.Get(), Owner.Get(), EQuitPreference::Quit, false);
			}
		});
	}

	// licence CC BY vyzaduje uvest autory primo ve hre
	List->AddSlot().AutoHeight().Padding(0.0f, 18.0f, 0.0f, 0.0f)
	[
		MetinStyle::Text(Tr(TEXT("Modely z fab.com, licence CC BY 4.0 (creativecommons.org/licenses/by/4.0), upravené pro hru:"))
			+ TEXT("\nJapanese Shrine - Traditional Temple (Aumiella), Japanese Torii Gate (FOXYSCA),\n")
			TEXT("pagoda and cherry blossom game scene baked (RobLi), Japanese Village House (tris),\n")
			TEXT("Hyena_A1, Hyena_A2 (Animated3D)\n")
			+ Tr(TEXT("Japonské hlasy postav vytvořil počítač, model Qwen3-TTS (licence Apache 2.0).")), 9, FLinearColor(0.7f, 0.7f, 0.7f), TEXT("Regular"))
	];
}

void SMetinMenu::ShowSound()
{
	AddTitle(Tr(TEXT("Hlasitost")), 14);
	AddChoice("Hlasitost", { TEXT("Vypnutý"), TEXT("Tichý"), TEXT("Hlasitý") }, ACombatGameMode::GetSoundLevel(), &ACombatGameMode::SetSoundLevel);
}

void SMetinMenu::ShowGraphics()
{
	const UGameUserSettings* Settings = UGameUserSettings::GetGameUserSettings();
	// uroven enginu zpatky na poradi volby
	auto Find = [](int32 Level) { return static_cast<int32>(Algo::LowerBound(QualityLevels, Level)); };

	// celkova kvalita prepise i dohled a stiny, ty se pak daji zmenit zvlast; textury meni jen ona, proto poznaji platnou volbu
	AddTitle(Tr(TEXT("Kvalita grafiky")), 14);
	AddChoice("Kvalita", { TEXT("Nízká"), TEXT("Střední"), TEXT("Vysoká"), TEXT("Ultra"), TEXT("Extrém") }, IsExtreme() ? ExtremeQuality : Find(Settings->GetTextureQuality()), &ApplyQuality);
	AddTitle(Tr(TEXT("Dohled")), 14);
	AddChoice("Dohled", { TEXT("Blízký"), TEXT("Střední"), TEXT("Daleký"), TEXT("Nejdelší") }, Find(Settings->GetViewDistanceQuality()), &ApplyViewDistance);
	AddTitle(Tr(TEXT("Stíny")), 14);
	AddChoice("Stiny", { TEXT("Vypnuté"), TEXT("Prosté"), TEXT("Plné"), TEXT("Jemné") }, Find(Settings->GetShadowQuality()), &ApplyShadows);
}

void SMetinMenu::ShowLanguage()
{
	AddChoice("Rec", { TEXT("Čeština"), TEXT("English") }, Language::Get(), [this](int32 Index) { if (Owner.IsValid()) { Owner->SetLanguage(Index); } });
}

void SMetinMenu::ShowControls()
{
	List->AddSlot().AutoHeight().HAlign(HAlign_Center).Padding(0.0f, 0.0f, 0.0f, 14.0f)
	[
		MetinStyle::Text(Tr(Waiting == EGameKey::Count ? TEXT("Klikni na klávesu, kterou chceš změnit.") : TEXT("Teď zmáčkni novou klávesu nebo tlačítko myši. Esc to zruší.")), 13, MetinStyle::Pale, TEXT("Regular"))
	];

	const TSharedRef<SHorizontalBox> Columns = SNew(SHorizontalBox);
	constexpr int32 Count = static_cast<int32>(EGameKey::Count);
	TSharedPtr<SVerticalBox> Column;
	for (int32 Index = 0; Index < Count; ++Index)
	{
		if (Index % ((Count + 1) / 2) == 0)
		{
			Columns->AddSlot().AutoWidth().Padding(16.0f, 0.0f)[ SAssignNew(Column, SVerticalBox) ];
		}
		const EGameKey Action = static_cast<EGameKey>(Index);
		const bool bWaits = Waiting == Action;
		const TSharedRef<SWidget> Button = MetinStyle::Button(bWaits ? FString(TEXT("...")) : KeyBindings::GetName(Action), [this, Action]()
		{
			Waiting = Action;
			Refresh();
			// klavesu zachyti toto okno, viz OnKeyDown
			FSlateApplication::Get().SetKeyboardFocus(SharedThis(this), EFocusCause::SetDirectly);
		}, bWaits, 13);
		Column->AddSlot().AutoHeight().Padding(0.0f, 3.0f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[ SNew(SBox).WidthOverride(270.0f)[ MetinStyle::Text(Tr(KeyBindings::GetLabel(Action)), 13, MetinStyle::Pale, TEXT("Regular")) ] ]
			+ SHorizontalBox::Slot().AutoWidth()[ SNew(SBox).WidthOverride(180.0f).HeightOverride(38.0f)[ Button ] ]
		];
		Spots.Add(FName("Klavesa", Index + 1), Button);
	}
	List->AddSlot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 14.0f)[ Columns ];
	AddButton("Vychozi", Tr(TEXT("Obnovit výchozí")), [this]()
	{
		KeyBindings::Reset();
		TakeKey(EKeys::Escape);
	});
}

void SMetinMenu::TakeKey(const FKey& Key)
{
	if (Key != EKeys::Escape)
	{
		KeyBindings::Set(Waiting, Key);
	}
	Waiting = EGameKey::Count;
	if (Owner.IsValid())
	{
		// pusteni stare klavesy by hra uz nepoznala a drzela by ji dal
		Owner->FlushPressedKeys();
	}
	Refresh();
	FSlateApplication::Get().SetAllUserFocusToGameViewport();
}

FReply SMetinMenu::OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event)
{
	if (Waiting == EGameKey::Count || !Event.GetKey().IsValid())
	{
		return FReply::Unhandled();
	}
	TakeKey(Event.GetKey());
	return FReply::Handled();
}

FReply SMetinMenu::OnPreviewMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event)
{
	if (Waiting == EGameKey::Count)
	{
		return FReply::Unhandled();
	}
	TakeKey(Event.GetEffectingButton());
	return FReply::Handled();
}

FReply SMetinMenu::OnMouseWheel(const FGeometry& Geometry, const FPointerEvent& Event)
{
	if (Waiting != EGameKey::Count)
	{
		TakeKey(Event.GetWheelDelta() > 0.0f ? EKeys::MouseScrollUp : EKeys::MouseScrollDown);
	}
	return FReply::Handled();
}

FVector2D SMetinMenu::GetCenter(FName Spot) const
{
	const TSharedPtr<SWidget>* Found = Spots.Find(Spot);
	return Found ? MetinStyle::GetCenter(*Found) : FVector2D::ZeroVector;
}
