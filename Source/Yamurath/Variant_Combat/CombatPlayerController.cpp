// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.


#include "Variant_Combat/CombatPlayerController.h"
#include "EnhancedInputSubsystems.h"
#include "InputMappingContext.h"
#include "GameFramework/HUD.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerStart.h"
#include "CombatCharacter.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "Blueprint/UserWidget.h"
#include "Yamurath.h"
#include "Widgets/Input/SVirtualJoystick.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "EnhancedInputComponent.h"
#include "Engine/GameViewportClient.h"
#include "Combat/ArmorRow.h"
#include "Combat/SInventoryPanel.h"
#include "Combat/WeaponRow.h"
#include "Combat/KeyBindings.h"
#include "Combat/Language.h"
#include "Combat/MetinHUD.h"
#include "Combat/MetinHudWidget.h"
#include "Combat/MetinStyle.h"
#include "Combat/SkillsComponent.h"
#include "Combat/SMetinMenu.h"
#include "Combat/SMetinTitle.h"
#include "Combat/STalkPanel.h"
#include "Combat/StatsComponent.h"
#include "CombatGameMode.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/PointLight.h"
#include "EngineUtils.h"
#include "GameFramework/GameUserSettings.h"
#include "InputKeyEventArgs.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/App.h"
#include "Misc/ConfigCacheIni.h"
#include "World/FlashEffect.h"
#include "World/LootPickup.h"
#include "World/Smith.h"
#include "Engine/SkeletalMesh.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"
#include "Serialization/ObjectAndNameAsStringProxyArchive.h"

/** The Czech number row types +ěščřžýáí, so the engine never reports the digits. This goes by the position of the key instead. */
class FDigitRowInput : public IInputProcessor
{
public:

	virtual void Tick(const float DeltaTime, FSlateApplication& SlateApp, TSharedRef<ICursor> Cursor) override {}

	virtual bool HandleKeyDownEvent(FSlateApplication& SlateApp, const FKeyEvent& Event) override
	{
		const FKey Digit = FindDigit(Event);
		return Digit.IsValid() && SlateApp.ProcessKeyDownEvent(FKeyEvent(Digit, Event.GetModifierKeys(), Event.GetUserIndex(), Event.IsRepeat(), Event.GetCharacter(), Event.GetKeyCode()));
	}

	virtual bool HandleKeyUpEvent(FSlateApplication& SlateApp, const FKeyEvent& Event) override
	{
		const FKey Digit = FindDigit(Event);
		return Digit.IsValid() && SlateApp.ProcessKeyUpEvent(FKeyEvent(Digit, Event.GetModifierKeys(), Event.GetUserIndex(), Event.IsRepeat(), Event.GetCharacter(), Event.GetKeyCode()));
	}

private:

	static FKey FindDigit(const FKeyEvent& Event)
	{
		const FKey Digits[] = { EKeys::Zero, EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
		const int32 Index = static_cast<int32>(Event.GetKeyCode()) - '0';
		return Index >= 0 && Index < 10 && Event.GetKey() != Digits[Index] ? Digits[Index] : EKeys::Invalid;
	}
};

ACombatPlayerController::ACombatPlayerController()
{
	bShowMouseCursor = true;
	HudWidgetClass = UMetinHudWidget::StaticClass();
}

void ACombatPlayerController::BeginPlay()
{
	Super::BeginPlay();

	// the game mode resets the rotation after the first possess
	SetControlRotation(FRotator(-30.0f, GetControlRotation().Yaw, 0.0f));

	UseGameInput();

	if (IsLocalPlayerController() && FSlateApplication::IsInitialized())
	{
		DigitRowInput = MakeShared<FDigitRowInput>();
		FSlateApplication::Get().RegisterInputPreProcessor(DigitRowInput);
	}

	if (IsLocalPlayerController() && HudWidgetClass)
	{
		HudWidget = CreateWidget<UMetinHudWidget>(this, HudWidgetClass);
		HudWidget->AddToViewport();
	}

	// the title screen waits for a click, automated runs have nobody to click
	if (IsLocalPlayerController() && !FApp::IsUnattended())
	{
		// engine warnings over the picture are for developers only
		GAreScreenMessagesEnabled = false;

		// more frames than the monitor can show only heat the card
		if (UGameUserSettings* Settings = UGameUserSettings::GetGameUserSettings())
		{
			Settings->SetFrameRateLimit(FMath::Max(60, FPlatformMisc::GetMaxRefreshRate()));
			Settings->ApplyNonResolutionSettings();
		}
		if (SMetinMenu::IsExtreme())
		{
			SMetinMenu::ApplyExtreme(true);
		}

		// a crash or a power cut costs 20 seconds at most
		FTimerHandle SaveTimer;
		GetWorldTimerManager().SetTimer(SaveTimer, this, &ACombatPlayerController::AutoSave, 20.0f, true);

		OpenTitle();
	}
}

void ACombatPlayerController::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (IsLocalPlayerController() && !FApp::IsUnattended())
	{
		SaveProgress();
	}
	if (InventoryPanel)
	{
		TogglePanel(bSmithOpen);
	}
	if (MenuPanel)
	{
		ToggleMenu();
	}
	CloseTalk();
	CloseTitle();
	if (UGameViewportClient* Viewport = GetWorld()->GetGameViewport(); Viewport && Subtitle)
	{
		Viewport->RemoveViewportWidgetContent(Subtitle.ToSharedRef());
	}
	if (DigitRowInput && FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(DigitRowInput);
	}

	Super::EndPlay(EndPlayReason);
}

int32 ACombatPlayerController::GetXPToNextLevel() const
{
	return FMath::RoundToInt(BaseXP * FMath::Pow(XPGrowth, static_cast<float>(Level - 1)));
}

void ACombatPlayerController::GainXP(int32 Amount)
{
	const int32 OldLevel = Level;
	XP += FMath::Max(0, Amount);

	while (XP >= GetXPToNextLevel())
	{
		XP -= GetXPToNextLevel();
		++Level;
	}

	ACombatCharacter* CombatCharacter = GetPawn<ACombatCharacter>();

	// a dead character gets the new level when it respawns
	if (Level == OldLevel || !CombatCharacter || CombatCharacter->GetStats()->IsDead())
	{
		return;
	}

	CombatCharacter->SetLevel(Level);
	RefreshPanel();
	AMetinHUD::ShowMessage(this, FString::Printf(TEXT("LEVEL %d!"), Level), FLinearColor(1.0f, 0.8f, 0.2f));
	ACombatGameMode::PlaySfx(CombatCharacter, FName("Level"));

	if (const ACombatGameMode* Mode = GetWorld()->GetAuthGameMode<ACombatGameMode>())
	{
		const FLinearColor LevelColor(1.0f, 0.65f, 0.12f);
		const FVector Feet = CombatCharacter->GetActorLocation() - FVector(0.0f, 0.0f, 85.0f);
		AFlashEffect::Spawn(GetWorld(), Mode->BeamMesh, Feet, LevelColor, FVector(1.0f, 1.0f, 0.2f), FVector(0.7f, 0.7f, 2.0f), 1.6f, CombatCharacter);
		AFlashEffect::Spawn(GetWorld(), Mode->RingMesh, Feet + FVector(0.0f, 0.0f, 10.0f), LevelColor, FVector(0.5f), FVector(4.0f), 0.9f, CombatCharacter);
		ACombatGameMode::PlayFx(CombatCharacter, "Level", FVector(0.0, 0.0, -90.0), 1.0f, true);
		AFlashEffect::SpawnLight(CombatCharacter, LevelColor, 90.0f, 1500.0f, 2.4f);
		AFlashEffect::SpawnSeal(CombatCharacter, "ZnakLevel", LevelColor, 380.0f, 3.2f);
	}
}

void ACombatPlayerController::ToggleMap()
{
	if (HudWidget && !TitlePanel)
	{
		HudWidget->ToggleMap();
	}
}

void ACombatPlayerController::UseSkill(int32 Index)
{
	if (ACombatCharacter* CombatCharacter = GetPawn<ACombatCharacter>())
	{
		CombatCharacter->GetSkills()->Use(Index);
	}
}

void ACombatPlayerController::UseHealthPotion()
{
	ACombatCharacter* CombatCharacter = GetPawn<ACombatCharacter>();

	if (CombatCharacter && HealthPotions > 0 && !CombatCharacter->GetStats()->IsDead() && CombatCharacter->GetStats()->GetHPPercent() < 1.0f)
	{
		--HealthPotions;
		AFlashEffect::SpawnLight(CombatCharacter, FLinearColor(1.0f, 0.12f, 0.08f), 25.0f, 600.0f, 0.8f);
		ACombatGameMode::PlaySfx(CombatCharacter, FName("Lektvar"), 0.6f);
		CombatCharacter->ApplyHealing(CombatCharacter->GetStats()->MaxHP * PotionPower, CombatCharacter);
		RefreshPanel();
	}
}

void ACombatPlayerController::UseManaPotion()
{
	ACombatCharacter* CombatCharacter = GetPawn<ACombatCharacter>();
	UStatsComponent* Stats = CombatCharacter ? CombatCharacter->GetStats() : nullptr;

	if (Stats && ManaPotions > 0 && !Stats->IsDead() && Stats->MP < Stats->MaxMP)
	{
		--ManaPotions;
		AFlashEffect::SpawnLight(CombatCharacter, FLinearColor(0.1f, 0.3f, 1.0f), 25.0f, 600.0f, 0.8f);
		ACombatGameMode::PlaySfx(CombatCharacter, FName("Lektvar"), 0.6f, 1.15f);
		Stats->MP = FMath::Min(Stats->MaxMP, Stats->MP + Stats->MaxMP * PotionPower);
		RefreshPanel();
	}
}

void ACombatPlayerController::PickUp()
{
	const APawn* Collector = GetPawn();
	if (!Collector)
	{
		return;
	}

	bool bFound = false;
	bool bNewItem = false;

	for (TActorIterator<ALootPickup> It(GetWorld()); It; ++It)
	{
		if (FVector::DistSquared(It->GetActorLocation(), Collector->GetActorLocation()) > FMath::Square(PickUpRadius))
		{
			continue;
		}

		switch (It->Type)
		{
		case ELootType::Yang:
			Yang += It->Amount;
			break;
		case ELootType::HealthPotion:
			HealthPotions += It->Amount;
			break;
		case ELootType::ManaPotion:
			ManaPotions += It->Amount;
			break;
		case ELootType::Weapon:
		case ELootType::Armor:
			if (!AddItem(It->Item, It->Bonuses))
			{
				continue;
			}
			bNewItem = true;
			break;
		}

		bFound = true;
		It->Destroy();
	}

	if (bFound)
	{
		ACombatGameMode::PlaySfx(Collector, bNewItem ? FName("Vec") : FName("Mince"), 0.6f);
		RefreshPanel();
	}
	else if (TalkPanel && TalkPanel->GetPerson())
	{
		TalkPanel->Confirm();
	}
	else if (bSmithOpen)
	{
		TogglePanel(true);
	}
	else if (ASmith* Person = FindPerson())
	{
		// the smith starts to work right away unless there is something new to say
		const EQuestState State = GetQuestState(GetQuestOf(Person));
		if (Person->bForge && State != EQuestState::Offered && State != EQuestState::Ready)
		{
			OpenForge();
			const float Length = Person->Say(FName(*(Person->Id.ToString() + TEXT("_Pozdrav"))));
			ShowSubtitle(Tr(Person->Title) + TEXT(":  ") + Tr(Person->Greeting), FMath::Max(4.0f, Length + 0.5f));
		}
		else
		{
			OpenTalk(Person);
		}
	}
}

bool ACombatPlayerController::IsWeapon(FName Item) const
{
	return WeaponTable && WeaponTable->FindRow<FWeaponRow>(RowOf(Item), TEXT("IsWeapon"), false);
}

bool ACombatPlayerController::AddItem(FName Row, const FBonusList& NewBonuses)
{
	TArray<FName>& Owned = IsWeapon(Row) ? OwnedWeapons : OwnedArmor;
	const int32 Rarity = NewBonuses.List.Num();

	if (Rarity == 0 && Owned.ContainsByPredicate([Row](const FName& Item) { return RowOf(Item) == Row; }))
	{
		const int32 Price = (30 + 25 * GetItemLevel(Row)) / 2;
		Yang += Price;
		AMetinHUD::ShowMessage(this, Tr(TEXT("{0} už máš, prodáno za {1} Yang"), { GetItemName(Row), Price }), FLinearColor(1.0f, 0.85f, 0.35f));
		return true;
	}
	if (!SInventoryPanel::HasRoomFor(this, Row))
	{
		AMetinHUD::ShowMessage(this, Tr(TEXT("Inventář je plný, něco prodej u kováře")), FLinearColor(1.0f, 0.4f, 0.3f));
		return false;
	}

	FName Item = Row;
	for (int32 Number = 1; Owned.Contains(Item); ++Number)
	{
		Item = FName(Row, Number);
	}
	Owned.Add(Item);
	if (Rarity > 0)
	{
		Bonuses.Add(Item, NewBonuses);
	}
	AMetinHUD::ShowMessage(this, Tr(TEXT("{0}: {1} (inventář {2})"), { FBonusList::GetRarity(Rarity), GetItemName(Item), KeyBindings::GetName(EGameKey::Inventory) }), FBonusList::GetColor(Rarity));
	return true;
}

void ACombatPlayerController::OpenForge()
{
	CloseTalk();
	if (!bSmithOpen)
	{
		TogglePanel(true);
	}
}

void ACombatPlayerController::ShowSubtitle(const FString& Line, float Seconds)
{
	UGameViewportClient* Viewport = GetWorld()->GetGameViewport();
	if (!Viewport)
	{
		return;
	}
	if (Subtitle)
	{
		Viewport->RemoveViewportWidgetContent(Subtitle.ToSharedRef());
	}
	const TSharedRef<STextBlock> Text = MetinStyle::Text(Line, 13, FLinearColor(1.0f, 0.93f, 0.8f), TEXT("Regular"));
	Text->SetAutoWrapText(true);
	Text->SetJustification(ETextJustify::Center);
	const TWeakObjectPtr<UWorld> World = GetWorld();
	const double End = World->GetTimeSeconds() + Seconds;
	Subtitle = SNew(SDPIScaler)
		.DPIScale_Lambda([World]() { return MetinStyle::GetScale(World.Get()); })
		.Visibility_Lambda([World, End]() { return World.IsValid() && World->GetTimeSeconds() < End ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
		[
			// tesne nad listou se zivoty, pres okna kovare a inventare
			SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(FMargin(0.0f, 0.0f, 0.0f, 118.0f))
			[
				SNew(SBox).MaxDesiredWidth(760.0f)
				[
					SNew(SBorder).BorderImage(MetinStyle::TipBrush()).Padding(FMargin(18.0f, 8.0f))[ Text ]
				]
			]
		];
	Viewport->AddViewportWidgetContent(Subtitle.ToSharedRef(), 50);
}

bool ACombatPlayerController::IsAtSmith() const
{
	for (TActorIterator<ASmith> It(GetWorld()); It; ++It)
	{
		if (It->bForge && GetPawn() && FVector::Dist(It->GetActorLocation(), GetPawn()->GetActorLocation()) < ASmith::TalkDistance)
		{
			return true;
		}
	}
	return false;
}

void ACombatPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);

	MoveTitle(DeltaTime);

	if (bSmithOpen && !IsAtSmith())
	{
		TogglePanel(true);
	}
	if (const ASmith* Person = TalkPanel ? TalkPanel->GetPerson() : nullptr; Person && (!GetPawn() || FVector::Dist(Person->GetActorLocation(), GetPawn()->GetActorLocation()) > ASmith::TalkDistance * 1.3f))
	{
		CloseTalk();
	}
	CheckVisits();
}

int32 ACombatPlayerController::GetItemLevel(FName Item) const
{
	const FArmorRow* Armor = ArmorTable ? ArmorTable->FindRow<FArmorRow>(RowOf(Item), TEXT("Item"), false) : nullptr;
	const FWeaponRow* Weapon = WeaponTable ? WeaponTable->FindRow<FWeaponRow>(RowOf(Item), TEXT("Item"), false) : nullptr;
	return Armor ? Armor->Level : Weapon ? Weapon->Level : 1;
}

FString ACombatPlayerController::GetItemName(FName Item) const
{
	const FArmorRow* Armor = ArmorTable ? ArmorTable->FindRow<FArmorRow>(RowOf(Item), TEXT("Item"), false) : nullptr;
	const FWeaponRow* Weapon = WeaponTable ? WeaponTable->FindRow<FWeaponRow>(RowOf(Item), TEXT("Item"), false) : nullptr;
	const FString Name = Armor ? Tr(Armor->DisplayName)
		: Weapon ? Tr(Weapon->DisplayName)
		: Item == FName("HealthPotion") || Item == FName("BuyHealth") ? Tr(TEXT("Červený lektvar"))
		: Item == FName("ManaPotion") || Item == FName("BuyMana") ? Tr(TEXT("Modrý lektvar"))
		: Item.ToString();
	return GetUpgrade(Item) > 0 ? FString::Printf(TEXT("%s +%d"), *Name, GetUpgrade(Item)) : Name;
}

int32 ACombatPlayerController::GetUpgradePrice(FName Item) const
{
	return (30 + 25 * GetItemLevel(Item)) * (GetUpgrade(Item) + 1);
}

void ACombatPlayerController::UpgradeItem(FName Item)
{
	const bool bOwned = OwnedWeapons.Contains(Item) || OwnedArmor.Contains(Item);
	if (!bOwned || !IsAtSmith() || GetUpgrade(Item) >= MaxUpgrade)
	{
		return;
	}
	if (Yang < GetUpgradePrice(Item))
	{
		AMetinHUD::ShowMessage(this, Tr(TEXT("Málo Yangů")), FLinearColor(1.0f, 0.4f, 0.3f));
		return;
	}

	const float Chance = GetUpgradeChance(Item);
	Yang -= GetUpgradePrice(Item);

	const bool bSuccess = FMath::FRand() < Chance;
	int32& Upgrade = Upgrades.FindOrAdd(Item);
	Upgrade = bSuccess ? Upgrade + 1 : FMath::Max(0, Upgrade - 1);

	AMetinHUD::ShowMessage(this, Tr(bSuccess ? TEXT("Povedlo se: {0}") : TEXT("Nepovedlo se, zbylo: {0}"), { GetItemName(Item) }), bSuccess ? FLinearColor(1.0f, 0.8f, 0.2f) : FLinearColor(1.0f, 0.4f, 0.3f));
	ACombatGameMode::PlaySfx(GetPawn(), bSuccess ? FName("Kovadlina") : FName("Nezdar"), 0.8f);

	// the item may be on the body right now
	EquipWeapon(EquippedWeapon);
	ApplyArmor();
	RefreshPanel();
}

float ACombatPlayerController::GetBonus(EItemBonus Kind) const
{
	float Sum = 0.0f;
	auto Add = [this, Kind, &Sum](FName Item)
	{
		if (const FBonusList* Found = Bonuses.Find(Item))
		{
			for (const FItemBonus& Bonus : Found->List)
			{
				Sum += Bonus.Kind == Kind ? Bonus.Value : 0.0f;
			}
		}
	};
	Add(EquippedWeapon);
	for (const FName& Worn : WornArmor)
	{
		Add(Worn);
	}
	return Sum;
}

int32 ACombatPlayerController::GetSellPrice(FName Item) const
{
	const FBonusList* Found = Bonuses.Find(Item);
	return (30 + 25 * GetItemLevel(Item)) / 2 * (1 + (Found ? Found->List.Num() : 0) + GetUpgrade(Item));
}

void ACombatPlayerController::SellItem(FName Item)
{
	const bool bOwned = OwnedWeapons.Contains(Item) || OwnedArmor.Contains(Item);
	if (!bOwned || !IsAtSmith() || EquippedWeapon == Item || IsWorn(Item))
	{
		return;
	}

	const int32 Price = GetSellPrice(Item);
	AMetinHUD::ShowMessage(this, Tr(TEXT("Prodáno: {0} za {1} Yang"), { GetItemName(Item), Price }), FLinearColor(1.0f, 0.85f, 0.35f));
	Yang += Price;
	OwnedWeapons.Remove(Item);
	OwnedArmor.Remove(Item);
	// the next piece may get the same name and must not inherit anything
	Upgrades.Remove(Item);
	Bonuses.Remove(Item);
	BagSpots.Remove(Item);
	SmithItem = NAME_None;
	ACombatGameMode::PlaySfx(GetPawn(), FName("Mince"), 0.6f);
	RefreshPanel();
}

void ACombatPlayerController::RerollBonuses(FName Item)
{
	FBonusList* Found = Bonuses.Find(Item);
	if (!Found || !IsAtSmith())
	{
		return;
	}
	if (Yang < GetRerollPrice(Item))
	{
		AMetinHUD::ShowMessage(this, Tr(TEXT("Málo Yangů")), FLinearColor(1.0f, 0.4f, 0.3f));
		return;
	}

	Yang -= GetRerollPrice(Item);
	*Found = FBonusList::Roll(Found->List.Num(), GetItemLevel(Item), OwnedWeapons.Contains(Item));
	ACombatGameMode::PlaySfx(GetPawn(), FName("Kovadlina"), 0.8f, 1.2f);
	ApplyArmor();
	RefreshPanel();
}

void ACombatPlayerController::SelectForSmith(FName Item)
{
	SmithItem = Item;
	RefreshPanel();
}

void ACombatPlayerController::BuyPotion(bool bHealth)
{
	if (!IsAtSmith())
	{
		return;
	}
	if (Yang < PotionPrice)
	{
		AMetinHUD::ShowMessage(this, Tr(TEXT("Málo Yangů")), FLinearColor(1.0f, 0.4f, 0.3f));
		return;
	}

	Yang -= PotionPrice;
	++(bHealth ? HealthPotions : ManaPotions);
	ACombatGameMode::PlaySfx(GetPawn(), FName("Mince"), 0.6f);
	RefreshPanel();
}

void ACombatPlayerController::WearArmor(FName RowName)
{
	const FArmorRow* Row = ArmorTable ? ArmorTable->FindRow<FArmorRow>(RowOf(RowName), TEXT("WearArmor")) : nullptr;

	if (!Row || !OwnedArmor.Contains(RowName))
	{
		return;
	}
	if (Row->Level > Level)
	{
		AMetinHUD::ShowMessage(this, Tr(TEXT("{0} se dá nosit od levelu {1}"), { GetItemName(RowName), Row->Level }), FLinearColor(1.0f, 0.4f, 0.3f));
		return;
	}

	const bool bTakeOff = WornArmor.Contains(RowName);
	if (bTakeOff && Row->Slot == EArmorSlot::Body)
	{
		return;
	}

	WornArmor.RemoveAll([this, Row](const FName& Worn)
	{
		const FArmorRow* Other = ArmorTable->FindRow<FArmorRow>(RowOf(Worn), TEXT("WearArmor"), false);
		return !Other || Other->Slot == Row->Slot;
	});
	if (!bTakeOff)
	{
		WornArmor.Add(RowName);
	}

	ApplyArmor();
	RefreshPanel();
	if (GetPawn())
	{
		ACombatGameMode::PlaySfx(GetPawn(), FName("Vec"), 0.5f, 0.8f);
	}
}

void ACombatPlayerController::ApplyArmor()
{
	float Defense = 0.0f;
	float HP = 0.0f;
	UStaticMesh* Helmet = nullptr;
	bool bShield = false;

	for (const FName& Worn : WornArmor)
	{
		if (const FArmorRow* Row = ArmorTable ? ArmorTable->FindRow<FArmorRow>(RowOf(Worn), TEXT("ApplyArmor"), false) : nullptr)
		{
			Defense += Row->Defense * GetUpgradePower(Worn);
			HP += Row->HP * GetUpgradePower(Worn);
			if (Row->Slot == EArmorSlot::Body)
			{
				BodyLook = Row->Mesh.LoadSynchronous();
			}
			Helmet = Row->HeadMesh ? Row->HeadMesh.Get() : Helmet;
			bShield |= Row->Slot == EArmorSlot::Shield;
		}
	}

	if (ACombatCharacter* CombatCharacter = GetPawn<ACombatCharacter>())
	{
		CombatCharacter->SetArmor(Defense + GetBonus(EItemBonus::Defense), HP + GetBonus(EItemBonus::Life), BodyLook, Helmet, bShield);
	}
}

static FString GetSlotName(int32 Slot)
{
	return FString::Printf(TEXT("%s%d"), FApp::IsUnattended() ? TEXT("Zkouska") : TEXT("Postava"), Slot);
}

void ACombatPlayerController::AutoSave()
{
	SaveProgress();
}

bool ACombatPlayerController::SaveProgress()
{
	// the title screen only looks through the characters, nothing may be written over them
	if (SaveSlot <= 0)
	{
		return false;
	}

	TArray<uint8> Bytes;
	FMemoryWriter Writer(Bytes, true);
	FObjectAndNameAsStringProxyArchive Archive(Writer, false);
	Archive.ArIsSaveGame = true;
	Archive.ArNoDelta = true;
	Serialize(Archive);

	return UGameplayStatics::SaveDataToSlot(Bytes, GetSlotName(SaveSlot), 0);
}

void ACombatPlayerController::ResetProgress()
{
	for (TFieldIterator<FProperty> It(GetClass()); It; ++It)
	{
		if (It->HasAnyPropertyFlags(CPF_SaveGame))
		{
			It->CopyCompleteValue_InContainer(this, GetClass()->GetDefaultObject());
		}
	}
}

bool ACombatPlayerController::LoadProgress(int32 Slot)
{
	// the copy from the last good start helps if the computer went off in the middle of a write
	const FString Main = GetSlotName(Slot);
	const FString Copy = Main + TEXT("_zaloha");

	for (const FString& Name : { Main, Copy })
	{
		ResetProgress();

		TArray<uint8> Bytes;
		if (!UGameplayStatics::LoadDataFromSlot(Bytes, Name, 0))
		{
			continue;
		}

		FMemoryReader Reader(Bytes, true);
		FObjectAndNameAsStringProxyArchive Archive(Reader, true);
		Archive.ArIsSaveGame = true;
		Serialize(Archive);

		if (!Reader.IsError() && Level > 0)
		{
			if (Name == Main)
			{
				UGameplayStatics::SaveDataToSlot(Bytes, Copy, 0);
			}
			return true;
		}
		UE_LOG(LogYamurath, Error, TEXT("Ulozena hra %s je poskozena"), *Name);
		ResetProgress();
	}
	return false;
}

void ACombatPlayerController::SetTarget(UStatsComponent* NewTarget)
{
	Target = NewTarget;
}

const UStatsComponent* ACombatPlayerController::GetTarget() const
{
	const UStatsComponent* Stats = Target.Get();
	const bool bVisible = Stats && !Stats->IsDead() && GetPawn() && FVector::Dist(Stats->GetOwner()->GetActorLocation(), GetPawn()->GetActorLocation()) < 2500.0f;
	return bVisible ? Stats : nullptr;
}

void ACombatPlayerController::UseGameInput()
{
	if (UGameViewportClient* Viewport = GetWorld()->GetGameViewport())
	{
		SetInputMode(FInputModeGameAndUI());
		// not CaptureDuringRightMouseDown: with it the engine throws every left press away and only a double click gets to the game
		Viewport->SetMouseCaptureMode(EMouseCaptureMode::CaptureDuringMouseDown);
	}
}

void ACombatPlayerController::OpenTitle()
{
	UGameViewportClient* Viewport = GetWorld()->GetGameViewport();

	if (!Viewport || TitlePanel)
	{
		return;
	}

	TitlePanel = SNew(SMetinTitle, this);
	Viewport->AddViewportWidgetContent(TitlePanel.ToSharedRef(), 5);
	SetInputMode(FInputModeUIOnly());

	if (HudWidget)
	{
		HudWidget->SetVisibility(ESlateVisibility::Collapsed);
	}
	if (AHUD* Hud = GetHUD())
	{
		Hud->bShowHUD = false;
	}

	SaveSlot = 0;
	for (int32 Slot = 1; Slot <= MaxCharacters; ++Slot)
	{
		const bool bUsed = UGameplayStatics::DoesSaveGameExist(GetSlotName(Slot), 0) || UGameplayStatics::DoesSaveGameExist(GetSlotName(Slot) + TEXT("_zaloha"), 0);
		const bool bLoaded = bUsed && LoadProgress(Slot);
		Characters[Slot - 1] = { bLoaded ? CharacterName : FString(), bLoaded ? Level : bUsed ? -1 : 0 };
	}
	GConfig->GetInt(TEXT("Yamurath"), TEXT("LastCharacter"), ChosenSlot, GGameUserSettingsIni);
	ChooseCharacter(ChosenSlot);

	TArray<AActor*> Cameras;
	UGameplayStatics::GetAllActorsWithTag(this, FName("Uvod"), Cameras);
	if (ACameraActor* Camera = Cameras.IsEmpty() ? nullptr : Cast<ACameraActor>(Cameras[0]))
	{
		// opened again it still stands at the hero, but the view of the village is remembered
		if (!TitleCamera.IsValid())
		{
			TitleCamera = Camera;
			TitleHome = TitleView = TitleGoal = Camera->GetActorTransform();
		}
		SetViewTarget(Camera);
	}
}

void ACombatPlayerController::MoveTitle(float DeltaTime)
{
	const float Blend = FMath::Min(1.0f, DeltaTime * 3.0f);

	if (TitlePanel && TitleCamera.IsValid())
	{
		TitleView.BlendWith(TitleGoal, Blend);
		TitleSway = FMath::Lerp(TitleSway, bChoosing ? 0.04f : 1.0f, Blend);
		UCameraComponent* Lens = TitleCamera->GetCameraComponent();
		Lens->SetFieldOfView(FMath::Lerp(Lens->FieldOfView, bChoosing ? 60.0f : 90.0f, Blend));

		// slow sway, near trees move against the pagoda
		const float Time = GetWorld()->GetTimeSeconds();
		SetViewTarget(TitleCamera.Get()); // possessing the hero takes the view back
		TitleCamera->SetActorLocationAndRotation(TitleView.TransformPosition(FVector(0.0, 160.0 * FMath::Sin(Time * 0.16), 25.0 * FMath::Sin(Time * 0.11)) * TitleSway),
			TitleView.Rotator() + FRotator(0.0, -1.6 * FMath::Sin(Time * 0.16) * TitleSway, 0.0));
	}

	if (bTurnHero && GetPawn())
	{
		const FRotator Goal(0.0f, HeroYaw, 0.0f);
		GetPawn()->SetActorRotation(FMath::RInterpTo(GetPawn()->GetActorRotation(), Goal, DeltaTime, 7.0f));
		// the player's own movement wins
		bTurnHero = !GetPawn()->GetActorRotation().Equals(Goal, 1.0f) && GetPawn()->GetVelocity().SizeSquared2D() < 1.0;
	}
}

void ACombatPlayerController::ShowCharacters(bool bShow)
{
	if (bShow == bChoosing || !GetPawn() || !TitleCamera.IsValid())
	{
		return;
	}
	bChoosing = bShow;
	bTurnHero = true;

	if (!bShow)
	{
		HeroYaw = GetControlRotation().Yaw;
		TitleGoal = TitleHome;
		if (TitleLight.IsValid())
		{
			TitleLight->Destroy();
		}
		return;
	}

	// the camera comes closer from where it stands and the hero turns to it, a little to the right of the list
	const FVector Hero = GetPawn()->GetActorLocation();
	const FVector Side = (TitleHome.GetLocation() - Hero).GetSafeNormal2D();
	const FRotator View = (-Side).Rotation();
	const FVector Left = -FRotationMatrix(View).GetUnitAxis(EAxis::Y);
	HeroYaw = Side.Rotation().Yaw;
	TitleGoal = FTransform(View, Hero + Side * 430.0 + Left * 75.0 + FVector(0.0, 0.0, 12.0));

	TitleLight = GetWorld()->SpawnActor<APointLight>(Hero + Side * 230.0 + Left * 170.0 + FVector(0.0, 0.0, 120.0), FRotator::ZeroRotator);
	if (TitleLight.IsValid())
	{
		TitleLight->SetMobility(EComponentMobility::Movable);
		TitleLight->PointLightComponent->SetAttenuationRadius(700.0f);
		TitleLight->PointLightComponent->SetIntensityUnits(ELightUnits::Candelas);
		TitleLight->PointLightComponent->SetIntensity(16.0f);
		TitleLight->PointLightComponent->SetLightColor(FLinearColor(1.0f, 0.86f, 0.68f));
		TitleLight->PointLightComponent->SetCastShadows(true);
	}
}

void ACombatPlayerController::ChooseCharacter(int32 Slot)
{
	ChosenSlot = FMath::Clamp(Slot, 1, MaxCharacters);
	if (GetCharacter(ChosenSlot).Level <= 0 || !LoadProgress(ChosenSlot))
	{
		ResetProgress();
	}
	DressHero();
}

void ACombatPlayerController::DeleteCharacter(int32 Slot)
{
	UGameplayStatics::DeleteGameInSlot(GetSlotName(Slot), 0);
	UGameplayStatics::DeleteGameInSlot(GetSlotName(Slot) + TEXT("_zaloha"), 0);
	Characters[Slot - 1] = FCharacterInfo();
	ChooseCharacter(Slot);
}

void ACombatPlayerController::StartGame(const FString& NewName)
{
	const int32 Saved = GetCharacter(ChosenSlot).Level;
	// an unreadable file must not be written over, the player may still want to rescue it
	if (Saved < 0 || (Saved == 0 && NewName.TrimStartAndEnd().IsEmpty()))
	{
		return;
	}
	if (Saved == 0)
	{
		SetCharacterName(NewName);
	}

	SaveSlot = ChosenSlot;
	SaveProgress();
	GConfig->SetInt(TEXT("Yamurath"), TEXT("LastCharacter"), ChosenSlot, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
	CloseTitle();
}

void ACombatPlayerController::ReturnToTitle()
{
	// the world starts again, EndPlay saves the progress
	UGameplayStatics::OpenLevel(this, FName(*UWorld::RemovePIEPrefix(GetWorld()->GetOutermost()->GetName())));
}

bool ACombatPlayerController::InputKey(const FInputKeyEventArgs& Params)
{
	// one notch of the wheel comes as a key too, and only that one can be set to something else
	if (Params.Key == EKeys::MouseWheelAxis)
	{
		return true;
	}

	FInputKeyEventArgs Game = Params;
	Game.Key = KeyBindings::Translate(Params.Key);
	if (!Game.Key.IsValid())
	{
		return false;
	}

	if (Game.Key == EKeys::RightMouseButton && !Params.Key.IsMouseButton() && Game.Event != IE_Repeat)
	{
		// the engine follows the mouse only while a mouse button holds it, a key on the keyboard has to ask for it
		Game.Event == IE_Pressed ? SetInputMode(FInputModeGameOnly()) : UseGameInput();
	}
	if ((Game.Key == EKeys::MouseScrollUp || Game.Key == EKeys::MouseScrollDown) && Game.Event == IE_Pressed)
	{
		Super::InputKey(FInputKeyEventArgs(Game.Viewport, Game.InputDevice, EKeys::MouseWheelAxis, Game.Key == EKeys::MouseScrollUp ? 1.0f : -1.0f, GetWorld()->GetDeltaSeconds(), 1, Game.EventTimestamp));
	}
	return Super::InputKey(Game);
}

void ACombatPlayerController::SetLanguage(int32 NewLanguage)
{
	Language::Set(NewLanguage);
	SetCharacterName(CharacterName);
	if (MenuPanel)
	{
		MenuPanel->Refresh();
	}
	if (TitlePanel)
	{
		TitlePanel->Refresh();
	}
	if (TalkPanel)
	{
		TalkPanel->Refresh();
	}
	RefreshPanel();
}

void ACombatPlayerController::CloseTitle()
{
	if (!TitlePanel)
	{
		return;
	}

	if (UGameViewportClient* Viewport = GetWorld()->GetGameViewport())
	{
		Viewport->RemoveViewportWidgetContent(TitlePanel.ToSharedRef());
	}
	ShowCharacters(false);
	TitlePanel.Reset();
	UseGameInput();
	FSlateApplication::Get().SetAllUserFocusToGameViewport();

	if (HudWidget)
	{
		HudWidget->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	}
	if (AHUD* Hud = GetHUD())
	{
		Hud->bShowHUD = true;
	}

	// the camera flies from the view of the village behind the hero
	SetViewTargetWithBlend(GetPawn(), 1.6f, VTBlend_EaseInOut, 2.0f);
}

void ACombatPlayerController::ToggleMenu()
{
	UGameViewportClient* Viewport = GetWorld()->GetGameViewport();

	if (!Viewport)
	{
		return;
	}

	if (MenuPanel)
	{
		Viewport->RemoveViewportWidgetContent(MenuPanel.ToSharedRef());
		MenuPanel.Reset();
		// the name field may have had the keyboard
		FSlateApplication::Get().SetAllUserFocusToGameViewport();
	}
	else
	{
		if (!TitlePanel)
		{
			// the key that turns the camera may still be holding the mouse
			UseGameInput();
		}
		MenuPanel = SNew(SMetinMenu, this);
		Viewport->AddViewportWidgetContent(MenuPanel.ToSharedRef(), 10);
	}

	SetPause(MenuPanel.IsValid());
}

void ACombatPlayerController::EquipWeapon(FName RowName)
{
	const FWeaponRow* Row = WeaponTable ? WeaponTable->FindRow<FWeaponRow>(RowOf(RowName), TEXT("EquipWeapon")) : nullptr;

	if (!Row)
	{
		return;
	}

	EquippedWeapon = RowName;

	if (ACombatCharacter* CombatCharacter = GetPawn<ACombatCharacter>())
	{
		FWeaponRow Improved = *Row;
		Improved.Damage *= GetUpgradePower(RowName);
		CombatCharacter->SetWeapon(Improved, GetUpgrade(RowName) >= 7);
	}
	RefreshPanel();
}

void ACombatPlayerController::ToggleInventory()
{
	TogglePanel(false);
}

void ACombatPlayerController::RefreshPanel()
{
	if (InventoryPanel)
	{
		const bool bSmith = bSmithOpen;
		TogglePanel(bSmith);
		TogglePanel(bSmith);
	}
	else if (TalkPanel)
	{
		TalkPanel->Refresh();
	}
}

void ACombatPlayerController::TogglePanel(bool bSmith)
{
	if (TitlePanel)
	{
		return;
	}

	UGameViewportClient* Viewport = GetWorld()->GetGameViewport();

	if (!Viewport)
	{
		return;
	}

	CloseTalk();

	// the key of the other panel switches to it
	const bool bOpen = !InventoryPanel || bSmithOpen != bSmith;

	if (InventoryPanel)
	{
		Viewport->RemoveViewportWidgetContent(InventoryPanel.ToSharedRef());
		InventoryPanel.Reset();
		bSmithOpen = false;
	}
	if (bOpen)
	{
		bSmithOpen = bSmith;
		InventoryPanel = SNew(SInventoryPanel, this, bSmith);
		Viewport->AddViewportWidgetContent(InventoryPanel.ToSharedRef());
	}
}

void ACombatPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();

	// only add IMCs for local player controllers
	if (IsLocalPlayerController())
	{
		// add the input mapping context
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
		{
			for (UInputMappingContext* CurrentContext : DefaultMappingContexts)
			{
				Subsystem->AddMappingContext(CurrentContext, 0);
			}

			// only add these IMCs if we're not using mobile touch input
			if (!ShouldUseTouchControls())
			{
				for (UInputMappingContext* CurrentContext : MobileExcludedMappingContexts)
				{
					Subsystem->AddMappingContext(CurrentContext, 0);
				}
			}
		}
	}

	if (UEnhancedInputComponent* EnhancedInputComponent = Cast<UEnhancedInputComponent>(InputComponent))
	{
		EnhancedInputComponent->BindAction(InventoryAction, ETriggerEvent::Started, this, &ACombatPlayerController::ToggleInventory);
		EnhancedInputComponent->BindAction(HealthPotionAction, ETriggerEvent::Started, this, &ACombatPlayerController::UseHealthPotion);
		EnhancedInputComponent->BindAction(ManaPotionAction, ETriggerEvent::Started, this, &ACombatPlayerController::UseManaPotion);
		EnhancedInputComponent->BindAction(PickUpAction, ETriggerEvent::Started, this, &ACombatPlayerController::PickUp);
		EnhancedInputComponent->BindAction(MenuAction, ETriggerEvent::Started, this, &ACombatPlayerController::ToggleMenu);

		InputComponent->BindKey(EKeys::M, IE_Pressed, this, &ACombatPlayerController::ToggleMap);
		InputComponent->BindKey(EKeys::J, IE_Pressed, this, &ACombatPlayerController::ToggleJournal);

		for (int32 Index = 0; Index < SkillActions.Num(); ++Index)
		{
			EnhancedInputComponent->BindAction(SkillActions[Index], ETriggerEvent::Started, this, &ACombatPlayerController::UseSkill, Index);
		}
	}

	// only spawn touch controls on local player controllers
	if (IsLocalPlayerController() && ShouldUseTouchControls())
	{
		// spawn the mobile controls widget
		MobileControlsWidget = CreateWidget<UUserWidget>(this, MobileControlsWidgetClass);

		if (MobileControlsWidget)
		{
			// add the controls to the player screen
			MobileControlsWidget->AddToPlayerScreen(0);

		} else {

			UE_LOG(LogYamurath, Error, TEXT("Could not spawn mobile controls widget."));

		}

	}
}

void ACombatPlayerController::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);

	// subscribe to the pawn's OnDestroyed delegate
	InPawn->OnDestroyed.AddDynamic(this, &ACombatPlayerController::OnPawnDestroyed);

	// look down at the character from behind
	SetControlRotation(FRotator(-30.0f, InPawn->GetActorRotation().Yaw, 0.0f));

	DressHero();
}

void ACombatPlayerController::DressHero()
{
	EquipWeapon(EquippedWeapon);
	OwnedWeapons.AddUnique(EquippedWeapon);
	ApplyArmor();

	if (ACombatCharacter* CombatCharacter = GetPawn<ACombatCharacter>())
	{
		CombatCharacter->SetLevel(Level);
	}

	SetCharacterName(CharacterName);
}

void ACombatPlayerController::SetCharacterName(const FString& NewName)
{
	CharacterName = NewName.TrimStartAndEnd().Left(16);

	if (const ACombatCharacter* CombatCharacter = GetPawn<ACombatCharacter>())
	{
		CombatCharacter->GetStats()->DisplayName = FText::FromString(CharacterName.IsEmpty() ? Tr(TEXT("Válečník")) : CharacterName);
	}
}

void ACombatPlayerController::SetRespawnTransform(const FTransform& NewRespawn)
{
	// save the new respawn transform
	RespawnTransform = NewRespawn;
}

void ACombatPlayerController::OnPawnDestroyed(AActor* DestroyedActor)
{
	// spawn a new character at the respawn transform
	if (ACombatCharacter* RespawnedCharacter = GetWorld()->SpawnActor<ACombatCharacter>(CharacterClass, RespawnTransform))
	{
		// possess the character
		Possess(RespawnedCharacter);
	}
}

bool ACombatPlayerController::ShouldUseTouchControls() const
{
	// are we on a mobile platform? Should we force touch?
	return SVirtualJoystick::ShouldDisplayTouchInterface() || bForceTouchControls;
}
