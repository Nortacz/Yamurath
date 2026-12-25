#include "Combat/MetinHudWidget.h"
#include "Combat/KeyBindings.h"
#include "Combat/Language.h"
#include "Blueprint/WidgetTree.h"
#include "Combat/SkillsComponent.h"
#include "Combat/SMetinMap.h"
#include "Combat/StatsComponent.h"
#include "CombatCharacter.h"
#include "CombatGameMode.h"
#include "CombatPlayerController.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Image.h"
#include "Components/NativeWidgetHost.h"
#include "Components/ProgressBar.h"
#include "Components/TextBlock.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Styling/CoreStyle.h"

static const FVector2D BottomCenter(0.5, 1.0);
static const FVector2D TopCenter(0.5, 0.0);
static constexpr int32 SkillSlots = 4;

// rozmery panelu z Tools/make_ui.py, merene od jeho leveho horniho rohu
static const FVector2D PanelSize(560.0, 124.0);
static const FVector2D HPCenter(54.0, 72.0);
static const FVector2D MPCenter(506.0, 72.0);
static constexpr double VesselSize = 72.0;
static constexpr double SlotY = 68.0;
static constexpr double SlotSize = 44.0;

/** Bod panelu prevedeny na posun od stredu spodni hrany obrazovky */
static FVector2D OnPanel(double X, double Y)
{
	return FVector2D(X - PanelSize.X * 0.5, Y - PanelSize.Y - 2.0);
}

static void Place(UCanvasPanel* Root, UWidget* Widget, const FVector2D& Anchor, const FVector2D& Position, const FVector2D& Size)
{
	UCanvasPanelSlot* Slot = Root->AddChildToCanvas(Widget);
	Slot->SetAnchors(FAnchors(Anchor.X, Anchor.Y));
	Slot->SetAlignment(FVector2D(0.5, 0.0));
	Slot->SetPosition(Position);
	Slot->SetSize(Size);

	// kliknuti skrz panel patri hre, jinak by se nedalo utocit
	Widget->SetVisibility(ESlateVisibility::HitTestInvisible);
}

UImage* UMetinHudWidget::AddImage(UCanvasPanel* Root, FName Art, const FVector2D& Anchor, const FVector2D& Position, const FVector2D& Size)
{
	UImage* Image = WidgetTree->ConstructWidget<UImage>();
	Image->SetBrushFromTexture(ACombatGameMode::FindArt(this, Art));
	Place(Root, Image, Anchor, Position, Size);
	return Image;
}

UMaterialInstanceDynamic* UMetinHudWidget::AddMaterial(UCanvasPanel* Root, FName Name, const FVector2D& Anchor, const FVector2D& Position, const FVector2D& Size)
{
	UImage* Image = WidgetTree->ConstructWidget<UImage>();
	UMaterialInstanceDynamic* Material = UMaterialInstanceDynamic::Create(ACombatGameMode::FindUIMaterial(this, Name), this);
	Image->SetBrushFromMaterial(Material);
	Place(Root, Image, Anchor, Position, Size);
	return Material;
}

UProgressBar* UMetinHudWidget::AddBar(UCanvasPanel* Root, const FVector2D& Anchor, const FVector2D& Position, const FVector2D& Size, const FLinearColor& Color)
{
	UProgressBar* Bar = WidgetTree->ConstructWidget<UProgressBar>();

	FProgressBarStyle Style;
	Style.BackgroundImage.DrawAs = ESlateBrushDrawType::NoDrawType;
	Style.FillImage.TintColor = FLinearColor::White;
	Style.FillImage.DrawAs = ESlateBrushDrawType::Box;
	Bar->SetWidgetStyle(Style);
	Bar->SetFillColorAndOpacity(Color);

	Place(Root, Bar, Anchor, Position, Size);
	return Bar;
}

UTextBlock* UMetinHudWidget::AddText(UCanvasPanel* Root, const FVector2D& Anchor, const FVector2D& Position, const FVector2D& Size, int32 FontSize)
{
	UTextBlock* Text = WidgetTree->ConstructWidget<UTextBlock>();
	FSlateFontInfo Font = FCoreStyle::GetDefaultFontStyle("Bold", FontSize);
	Font.OutlineSettings = FFontOutlineSettings(FontSize > 14 ? 2 : 1, FLinearColor(0.0f, 0.0f, 0.0f, 0.85f));
	Text->SetFont(Font);
	Text->SetJustification(ETextJustify::Center);
	Place(Root, Text, Anchor, Position, Size);
	return Text;
}

UNativeWidgetHost* UMetinHudWidget::AddMap(UCanvasPanel* Root, bool bBig, const FVector2D& Anchor, const FVector2D& Position, const FVector2D& Size)
{
	UNativeWidgetHost* Host = WidgetTree->ConstructWidget<UNativeWidgetHost>();
	Host->SetContent(SNew(SMetinMap, GetOwningPlayer<ACombatPlayerController>()).Big(bBig));
	Place(Root, Host, Anchor, Position, Size);
	return Host;
}

bool UMetinHudWidget::Initialize()
{
	if (!Super::Initialize())
	{
		return false;
	}

	// Blueprint potomek uz ma vlastni vzhled
	if (!WidgetTree || WidgetTree->RootWidget)
	{
		return true;
	}

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>();
	WidgetTree->RootWidget = Root;

	const FVector2D Panel = OnPanel(PanelSize.X * 0.5, 0.0);
	AddImage(Root, "Panel", BottomCenter, Panel, PanelSize);

	const FVector2D Half(0.0, VesselSize * 0.5);
	HPVessel = AddMaterial(Root, "Nadoba", BottomCenter, OnPanel(HPCenter.X, HPCenter.Y) - Half, FVector2D(VesselSize));
	MPVessel = AddMaterial(Root, "Nadoba", BottomCenter, OnPanel(MPCenter.X, MPCenter.Y) - Half, FVector2D(VesselSize));
	HPVessel->SetVectorParameterValue(FName("Color"), FLinearColor(1.0f, 0.035f, 0.02f));
	MPVessel->SetVectorParameterValue(FName("Color"), FLinearColor(0.03f, 0.18f, 1.0f));

	for (int32 Index = 0; Index < SkillSlots + 2; ++Index)
	{
		const bool bPotion = Index >= SkillSlots;
		const FVector2D Center = OnPanel(145.0 + 52.0 * Index + (bPotion ? 10.0 : 0.0), SlotY);
		const FName Icons[] = { "Kouzlo1", "Kouzlo2", "Kouzlo3", "Kouzlo4", "HealthPotion", "ManaPotion" };

		UMaterialInstanceDynamic* Icon = AddMaterial(Root, "Kouzlo", BottomCenter, Center - FVector2D(0.0, SlotSize * 0.5), FVector2D(SlotSize));
		Icon->SetTextureParameterValue(FName("Icon"), ACombatGameMode::FindArt(this, Icons[Index]));
		SlotIcons.Add(Icon);
		SlotFlash.Add(0.0f);
		SlotLeft.Add(0.0f);

		UTextBlock* Key = AddText(Root, BottomCenter, Center + FVector2D(3.0, -23.0), FVector2D(SlotSize, 16.0), 8);
		Key->SetJustification(ETextJustify::Left);
		Key->SetColorAndOpacity(FLinearColor(1.0f, 0.86f, 0.55f));
		SlotKeys.Add(Key);

		SlotTexts.Add(bPotion
			? AddText(Root, BottomCenter, Center + FVector2D(10.0, 6.0), FVector2D(26.0, 18.0), 10)
			: AddText(Root, BottomCenter, Center + FVector2D(0.0, -15.0), FVector2D(SlotSize, 30.0), 17));
	}

	XPBar = AddBar(Root, BottomCenter, OnPanel(280.0, 97.5), FVector2D(330.0, 9.0), FLinearColor(1.0f, 0.55f, 0.06f));
	StaminaBar = AddBar(Root, BottomCenter, OnPanel(280.0, -10.0), FVector2D(200.0, 5.0), FLinearColor(0.55f, 0.85f, 0.25f));
	AddImage(Root, "PanelVrch", BottomCenter, Panel, PanelSize);
	XPText = AddText(Root, BottomCenter, OnPanel(280.0, 95.0), FVector2D(330.0, 15.0), 8);
	LevelText = AddText(Root, BottomCenter, OnPanel(280.0, 13.0), FVector2D(44.0, 26.0), 14);
	LevelText->SetColorAndOpacity(FLinearColor(1.0f, 0.88f, 0.6f));
	HPText = AddText(Root, BottomCenter, OnPanel(HPCenter.X, HPCenter.Y - 15.0), FVector2D(VesselSize, 32.0), 10);
	MPText = AddText(Root, BottomCenter, OnPanel(MPCenter.X, MPCenter.Y - 15.0), FVector2D(VesselSize, 32.0), 10);

	TargetFrame = AddImage(Root, "Cil", TopCenter, FVector2D(0, 26), FVector2D(460, 62));
	TargetBar = AddBar(Root, TopCenter, FVector2D(0, 63), FVector2D(396, 11), FLinearColor(0.85f, 0.04f, 0.02f));
	TargetText = AddText(Root, TopCenter, FVector2D(0, 34), FVector2D(440, 24), 13);

	QuestText = AddText(Root, FVector2D(1.0, 0.0), FVector2D(-196, 276), FVector2D(360, 320), 12);
	QuestText->SetJustification(ETextJustify::Right);
	QuestText->SetColorAndOpacity(FLinearColor(1.0f, 0.88f, 0.62f));
	QuestText->SetAutoWrapText(true);

	RoundMap = AddMap(Root, false, FVector2D(1.0, 0.0), FVector2D(-136, 16), FVector2D(236, 250));
	BigMap = AddMap(Root, true, FVector2D(0.5, 0.5), FVector2D(0, -474), FVector2D(800, 800));
	BigMap->SetVisibility(ESlateVisibility::Collapsed);

	return true;
}

void UMetinHudWidget::ToggleMap()
{
	if (BigMap)
	{
		BigMap->SetVisibility(IsMapOpen() ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);
	}
}

bool UMetinHudWidget::IsMapOpen() const
{
	return BigMap && BigMap->GetVisibility() != ESlateVisibility::Collapsed;
}

void UMetinHudWidget::UpdateVessel(UMaterialInstanceDynamic* Material, float& Shown, float Real, float DeltaTime)
{
	Shown = FMath::FInterpTo(Shown, Real, DeltaTime, 5.0f);
	Material->SetScalarParameterValue(FName("Fill"), Shown);
	Material->SetScalarParameterValue(FName("Boil"), 1.0f - FMath::SmoothStep(0.12f, 0.42f, Shown));
}

void UMetinHudWidget::UpdateSlot(int32 Index, float Cooldown, float Left, bool bUsable, float DeltaTime)
{
	SlotFlash[Index] = SlotLeft[Index] > 0.0f && Left <= 0.0f ? 1.0f : FMath::Max(0.0f, SlotFlash[Index] - DeltaTime * 1.6f);
	SlotLeft[Index] = Left;
	SlotKeys[Index]->SetText(KeyBindings::Get(static_cast<EGameKey>(static_cast<int32>(EGameKey::Skill1) + Index)).GetDisplayName(false));
	SlotIcons[Index]->SetScalarParameterValue(FName("Cool"), Left / FMath::Max(0.1f, Cooldown));
	SlotIcons[Index]->SetScalarParameterValue(FName("Flash"), SlotFlash[Index]);
	SlotIcons[Index]->SetScalarParameterValue(FName("Missing"), bUsable ? 0.0f : 1.0f);
}

void UMetinHudWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);

	const ACombatPlayerController* PC = GetOwningPlayer<ACombatPlayerController>();
	const ACombatCharacter* Character = PC ? PC->GetPawn<ACombatCharacter>() : nullptr;

	if (!Character || !HPVessel)
	{
		return;
	}

	// na jejim miste je otevreny inventar
	RoundMap->SetVisibility(PC->GetInventoryPanel() ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);

	FString Quests;
	int32 Shown = 0;
	for (const TPair<FName, int32>& Quest : PC->GetActiveQuests())
	{
		if (const FQuestRow* Row = PC->FindQuest(Quest.Key); Row && ++Shown <= 5)
		{
			Quests += Tr(Row->Title) + TEXT("\n") + PC->DescribeQuest(Quest.Key) + TEXT("\n\n");
		}
	}
	QuestText->SetText(FText::FromString(Quests));
	QuestText->SetVisibility(RoundMap->GetVisibility());

	const UStatsComponent* Stats = Character->GetStats();
	UpdateVessel(HPVessel, HPShown, Stats->GetHPPercent(), InDeltaTime);
	UpdateVessel(MPVessel, MPShown, Stats->MP / FMath::Max(1.0f, Stats->MaxMP), InDeltaTime);
	XPBar->SetPercent(static_cast<float>(PC->XP) / PC->GetXPToNextLevel());
	HPText->SetText(FText::FromString(FString::Printf(TEXT("%.0f\n/ %.0f"), Stats->HP, Stats->MaxHP)));
	MPText->SetText(FText::FromString(FString::Printf(TEXT("%.0f\n/ %.0f"), Stats->MP, Stats->MaxMP)));
	XPText->SetText(FText::FromString(Tr(TEXT("zkušenosti  {0} / {1}"), { PC->XP, PC->GetXPToNextLevel() })));
	LevelText->SetText(FText::AsNumber(PC->Level));
	StaminaBar->SetPercent(Character->GetStamina() / ACombatCharacter::MaxStamina);
	StaminaBar->SetVisibility(Character->GetStamina() < ACombatCharacter::MaxStamina ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);

	const USkillsComponent* Skills = Character->GetSkills();
	for (int32 Index = 0; Index < SkillSlots; ++Index)
	{
		const FSkill& Skill = Skills->Skills[Index];
		const float Left = Skills->GetCooldownLeft(Index);
		UpdateSlot(Index, Skill.Cooldown, Left, Stats->MP >= Skill.Mana, InDeltaTime);
		SlotTexts[Index]->SetText(Left > 0.0f ? FText::AsNumber(FMath::CeilToInt(Left)) : FText::GetEmpty());
	}
	const int32 Potions[] = { PC->HealthPotions, PC->ManaPotions };
	for (int32 Index = 0; Index < 2; ++Index)
	{
		UpdateSlot(SkillSlots + Index, 1.0f, 0.0f, Potions[Index] > 0, InDeltaTime);
		SlotTexts[SkillSlots + Index]->SetText(FText::AsNumber(Potions[Index]));
	}

	const UStatsComponent* Target = PC->GetTarget();
	for (UWidget* Widget : TArray<UWidget*>{ TargetFrame, TargetBar, TargetText })
	{
		Widget->SetVisibility(Target ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
	}
	if (Target)
	{
		TargetBar->SetPercent(Target->GetHPPercent());
		TargetText->SetText(FText::FromString(FString::Printf(TEXT("Lv %d  %s   %.0f / %.0f"), Target->Level, *Tr(Target->DisplayName), Target->HP, Target->MaxHP)));
	}

}
