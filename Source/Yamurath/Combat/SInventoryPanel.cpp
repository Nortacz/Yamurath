#include "Combat/SInventoryPanel.h"
#include "Combat/KeyBindings.h"
#include "Combat/Language.h"
#include "Brushes/SlateNoResource.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Combat/ArmorRow.h"
#include "Combat/MetinStyle.h"
#include "Combat/StatsComponent.h"
#include "Combat/WeaponRow.h"
#include "CombatCharacter.h"
#include "CombatGameMode.h"
#include "CombatPlayerController.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Input/DragAndDrop.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SCanvas.h"
#include "Widgets/SOverlay.h"
#include "Widgets/SToolTip.h"
#include "Widgets/Text/STextBlock.h"

using namespace MetinStyle;

namespace
{
	constexpr float Cell = 58.0f;
	constexpr int32 Columns = 5;
	constexpr int32 Rows = 8;

	const FSlateBrush* CellBrush()
	{
		static const FSlateBrush Brush = Skin(TEXT("Policko"), 10.0f, 10.0f);
		return &Brush;
	}

	const FSlateBrush* PickedBrush()
	{
		static const FSlateBrush Brush = Skin(TEXT("PolickoVybrane"), 10.0f, 10.0f);
		return &Brush;
	}

	/** Pruhledne tlacitko, ktere se pod mysi zlate oramuje */
	const FButtonStyle* TileStyle()
	{
		static const FButtonStyle Style = FButtonStyle()
			.SetNormal(FSlateNoResource())
			.SetHovered(FSlateRoundedBoxBrush(FLinearColor(1.0f, 0.7f, 0.2f, 0.12f), 3.0f, Gold, 1.5f))
			.SetPressed(FSlateRoundedBoxBrush(FLinearColor(1.0f, 0.7f, 0.2f, 0.25f), 3.0f, Gold, 1.5f))
			.SetNormalPadding(FMargin(0.0f))
			.SetPressedPadding(FMargin(1.0f, 1.0f, 0.0f, 0.0f));
		return &Style;
	}

	/** Vec, kterou hrac prave tahne mysi */
	class FItemDrag : public FGameDragDropOperation
	{
	public:

		DRAG_DROP_OPERATOR_TYPE(FItemDrag, FGameDragDropOperation)

		FName Item;

		/** Za kolikaty radek od horniho kraje ji drzi */
		int32 GrabbedRow = 0;
		FSlateBrush Picture;

		// zakladni trida ho ma chraneny, bez nej by se tazeny obrazek nekreslil
		using FGameDragDropOperation::Construct;

		virtual TSharedPtr<SWidget> GetDefaultDecorator() const override
		{
			return SNew(SImage).Image(&Picture).ColorAndOpacity(FLinearColor(1.0f, 1.0f, 1.0f, 0.85f));
		}
	};

	/** Policko, na ktere jde kliknout i za nej vec odtahnout */
	class SItemButton : public SButton
	{
	public:

		FName Item;
		FSlateBrush Picture;

		virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& Event) override
		{
			FReply Reply = SButton::OnMouseButtonDown(MyGeometry, Event);
			return Event.GetEffectingButton() == EKeys::LeftMouseButton ? Reply.DetectDrag(SharedThis(this), EKeys::LeftMouseButton) : Reply;
		}

		virtual FReply OnDragDetected(const FGeometry& MyGeometry, const FPointerEvent& Event) override
		{
			Release();
			const FVector2D Size = MyGeometry.GetDrawSize();
			const double Inside = MyGeometry.AbsoluteToLocal(Event.GetScreenSpacePosition()).Y / MyGeometry.GetLocalSize().Y;

			const TSharedRef<FItemDrag> Drag = MakeShared<FItemDrag>();
			Drag->Item = Item;
			Drag->GrabbedRow = FMath::Clamp(FMath::FloorToInt(Inside * Picture.ImageSize.Y / Cell), 0, FMath::RoundToInt(Picture.ImageSize.Y / Cell) - 1);
			Drag->Picture = Picture;
			Drag->Picture.ImageSize = FVector2f(Size);
			Drag->Construct();
			return FReply::Handled().BeginDragDrop(Drag);
		}
	};
}

void SInventoryPanel::AddSlot(const TSharedRef<SCanvas>& Canvas, const FVector2D& At, int32 Height, const FTile* Tile)
{
	const TSharedRef<SOverlay> Content = SNew(SOverlay);
	// vic prazdnych policek na vysku, vec je pres vsechna
	const bool bPicked = Tile && bSmith && Owner->GetSmithItem() == Tile->Item;
	const FBonusList* Bonuses = Tile ? Owner->GetBonuses(Tile->Item) : nullptr;
	const int32 Rarity = Bonuses ? Bonuses->List.Num() : 0;
	// policko vzacne veci ma nadech jeji barvy
	const FLinearColor Tint = Rarity > 0 && !bPicked ? FMath::Lerp(FLinearColor::White, FBonusList::GetColor(Rarity) * 2.2f, 0.75f) : FLinearColor::White;
	Content->AddSlot()[SNew(SImage).Image(bPicked ? PickedBrush() : CellBrush()).ColorAndOpacity(Tint)];

	if (Tile)
	{
		const TSharedPtr<FSlateBrush> Brush = MakeShared<FSlateBrush>();
		Brush->SetResourceObject(Tile->Icon);
		Brush->ImageSize = FVector2f(Cell, Cell * Tile->Height);
		Brushes.Add(Brush);

		const TSharedRef<SOverlay> Picture = SNew(SOverlay)
			+ SOverlay::Slot()
			[
				SNew(SImage).Image(Brush.Get()).ColorAndOpacity(Tile->bAllowed ? FLinearColor::White : FLinearColor(0.5f, 0.16f, 0.14f, 0.8f))
			];
		const int32 Upgrade = Owner->GetUpgrade(Tile->Item);
		if (Upgrade > 0)
		{
			Picture->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(0.0f, 0.0f, 4.0f, 2.0f)[Text(FString::Printf(TEXT("+%d"), Upgrade), 11, Gold)];
		}
		if (Tile->Count > 0)
		{
			Picture->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(0.0f, 0.0f, 4.0f, 2.0f)[Text(FString::FromInt(Tile->Count), 11, FLinearColor::White)];
		}

		const TSharedRef<SVerticalBox> Lines = SNew(SVerticalBox);
		if (Rarity > 0)
		{
			Lines->AddSlot().AutoHeight()[Text(FBonusList::GetRarity(Rarity), 10, FBonusList::GetColor(Rarity), TEXT("Regular"))];
			for (const FItemBonus& Bonus : Bonuses->List)
			{
				Lines->AddSlot().AutoHeight()[Text(Bonus.Describe(), 11, FBonusList::GetColor(1), TEXT("Regular"))];
			}
		}

		const TSharedRef<SItemButton> Button = SNew(SItemButton)
			.ButtonStyle(TileStyle())
			.ContentPadding(FMargin(0.0f))
			// jen presny klik bez uchopeni mysi pusti tazeni
			.ClickMethod(EButtonClickMethod::PreciseClick)
			// fokus zustane hre, jinak by mezernik po kliknuti mackal tlacitko
			.IsFocusable(false)
			.OnClicked_Lambda([Action = Tile->Click]() { Action(); return FReply::Handled(); })
			.ToolTip(SNew(SToolTip).BorderImage(TipBrush()).TextMargin(FMargin(12.0f, 8.0f))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[Text(Owner->GetItemName(Tile->Item), 13, Rarity > 0 ? FBonusList::GetColor(Rarity) : Gold)]
				+ SVerticalBox::Slot().AutoHeight()[Lines]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 4.0f, 0.0f, 0.0f)[Text(Tile->Tip, 11, Pale, TEXT("Regular"))]
			])
			[
				Picture
			];
		Button->Item = Tile->Item;
		Button->Picture = *Brush;
		Content->AddSlot()[Button];
		Tiles.Add(Tile->Item, Button);
	}

	Canvas->AddSlot().Position(At * Cell).Size(FVector2D(Cell - 2.0f, Cell * Height - 2.0f))[Content];
}

TSharedRef<SWidget> SInventoryPanel::MakeWindow(const FString& Title, const TSharedRef<SWidget>& Content) const
{
	return Window(Title, Content, [Weak = Owner, bOpen = bSmith]()
	{
		if (Weak.IsValid())
		{
			Weak->TogglePanel(bOpen);
		}
	}, FMargin(10.0f, 10.0f, 10.0f, 8.0f));
}

TMap<FName, int32> SInventoryPanel::Arrange(const TMap<FName, int32>& Items, const TMap<FName, int32>& Saved)
{
	TMap<FName, int32> Result;
	bool bCovered[Rows][Columns] = {};
	auto Place = [&Result, &bCovered](FName Item, int32 Height, int32 Spot)
	{
		const int32 Row = Spot / Columns, Column = Spot % Columns;
		bool bFree = Spot >= 0 && Row + Height <= Rows;
		for (int32 Step = 0; Step < Height && bFree; ++Step)
		{
			bFree = !bCovered[Row + Step][Column];
		}
		for (int32 Step = 0; Step < Height && bFree; ++Step)
		{
			bCovered[Row + Step][Column] = true;
		}
		if (bFree)
		{
			Result.Add(Item, Spot);
		}
	};
	auto PlaceRest = [&Items, &Result, &Place](int32 Height)
	{
		for (const TPair<FName, int32>& Item : Items)
		{
			for (int32 Spot = 0; Spot < Rows * Columns && (Height == 0 || Item.Value == Height) && !Result.Contains(Item.Key); ++Spot)
			{
				Place(Item.Key, Item.Value, Spot);
			}
		}
	};

	for (const TPair<FName, int32>& Item : Items)
	{
		if (const int32* Spot = Saved.Find(Item.Key))
		{
			Place(Item.Key, Item.Value, *Spot);
		}
	}
	PlaceRest(0);
	if (Result.Num() < Items.Num())
	{
		// mezi rozhazenymi vecmi zbyla jen kratka mista: vsechno znovu od nejvyssich
		Result.Reset();
		FMemory::Memzero(bCovered);
		PlaceRest(3);
		PlaceRest(2);
		PlaceRest(1);
	}
	return Result;
}

bool SInventoryPanel::HasRoomFor(const ACombatPlayerController* PC, FName Item)
{
	auto HeightOf = [PC](FName Name)
	{
		const FArmorRow* Armor = PC->GetArmorTable() ? PC->GetArmorTable()->FindRow<FArmorRow>(ACombatPlayerController::RowOf(Name), TEXT("HasRoomFor"), false) : nullptr;
		return !Armor ? 3 : Armor->Slot == EArmorSlot::Body ? 2 : 1;
	};

	TMap<FName, int32> Items = { { FName("HealthPotion"), 1 }, { FName("ManaPotion"), 1 }, { FName("Nova"), HeightOf(Item) } };
	for (const TArray<FName>& Owned : { PC->GetOwnedWeapons(), PC->GetOwnedArmor() })
	{
		for (const FName& Name : Owned)
		{
			// i nasazene veci: musi byt kam je sundat
			Items.Add(Name, HeightOf(Name));
		}
	}
	return Arrange(Items, TMap<FName, int32>()).Num() == Items.Num();
}

void SInventoryPanel::Construct(const FArguments& InArgs, ACombatPlayerController* InOwner, bool bInSmith)
{
	Owner = InOwner;
	bSmith = bInSmith;

	const TWeakObjectPtr<ACombatPlayerController> Weak = InOwner;
	const FString WearHint = TEXT("\n") + Tr(bSmith ? TEXT("Klikni: vybrat k vylepšení") : TEXT("Klikni: nasadit"));
	TMap<FName, FTile> Worn;
	TArray<FTile> Bag;

	// v inventari klik vec nasadi, u kovare ji vybere
	auto Click = [Weak, this](FName Item, void (ACombatPlayerController::*Use)(FName)) -> TFunction<void()>
	{
		return [Weak, Item, Use, bPick = bSmith]()
		{
			if (Weak.IsValid())
			{
				bPick ? Weak->SelectForSmith(Item) : (Weak.Get()->*Use)(Item);
			}
		};
	};

	for (const FName& Item : InOwner->GetOwnedWeapons())
	{
		if (const FWeaponRow* Row = InOwner->GetWeaponTable() ? InOwner->GetWeaponTable()->FindRow<FWeaponRow>(ACombatPlayerController::RowOf(Item), TEXT("SInventoryPanel"), false) : nullptr)
		{
			const bool bWorn = InOwner->GetEquippedWeapon() == Item;
			FTile Tile;
			Tile.Item = Item;
			Tile.Icon = Row->Icon;
			Tile.Height = 3;
			Tile.Tip = Tr(TEXT("Meč\nÚtok +{0}\nRychlost útoku {1} %\nDosah {2} m"), { FMath::RoundToInt(Row->Damage * InOwner->GetUpgradePower(Item)), FMath::RoundToInt(Row->AttackSpeed * 100.0f), FString::Printf(TEXT("%.1f"), Row->Reach / 100.0f) }) + (bWorn && !bSmith ? FString() : WearHint);
			Tile.Click = Click(Item, &ACombatPlayerController::EquipWeapon);
			bWorn ? (void)Worn.Add(FName("Weapon"), Tile) : (void)Bag.Add(Tile);
		}
	}

	const TCHAR* KindNames[] = { TEXT("Zbroj"), TEXT("Helma"), TEXT("Štít"), TEXT("Boty") };
	const FName Places[] = { FName("Body"), FName("Helmet"), FName("Shield"), FName("Boots") };
	for (int32 Kind = 0; Kind < UE_ARRAY_COUNT(KindNames); ++Kind)
	{
		for (const FName& Item : InOwner->GetOwnedArmor())
		{
			const FArmorRow* Row = InOwner->GetArmorTable() ? InOwner->GetArmorTable()->FindRow<FArmorRow>(ACombatPlayerController::RowOf(Item), TEXT("SInventoryPanel"), false) : nullptr;
			if (Row && static_cast<int32>(Row->Slot) == Kind)
			{
				const bool bWorn = InOwner->IsWorn(Item);
				const float Power = InOwner->GetUpgradePower(Item);
				FTile Tile;
				Tile.Item = Item;
				Tile.Icon = Row->Icon;
				Tile.Height = Row->Slot == EArmorSlot::Body ? 2 : 1;
				Tile.bAllowed = bWorn || Row->Level <= InOwner->Level;
				Tile.Tip = Tr(KindNames[Kind]) + TEXT("\n") + Tr(TEXT("Obrana +{0}"), { FString::Printf(TEXT("%.1f"), Row->Defense * Power) });
				Tile.Tip += Row->HP > 0.0f ? TEXT("\n") + Tr(TEXT("Život +{0}"), { FMath::RoundToInt(Row->HP * Power) }) : FString();
				Tile.Tip += TEXT("\n") + Tr(TEXT("Od levelu {0}"), { Row->Level });
				Tile.Tip += !bWorn || bSmith ? (Tile.bAllowed || bSmith ? WearHint : TEXT("\n") + Tr(TEXT("Na tuhle věc máš malý level"))) : Row->Slot != EArmorSlot::Body ? TEXT("\n") + Tr(TEXT("Klikni: sundat")) : FString();
				Tile.Click = Click(Item, &ACombatPlayerController::WearArmor);
				bWorn ? (void)Worn.Add(Places[Kind], Tile) : (void)Bag.Add(Tile);
			}
		}
	}

	const ACombatGameMode* Mode = InOwner->GetWorld()->GetAuthGameMode<ACombatGameMode>();
	for (const bool bHealth : { true, false })
	{
		const int32 Count = bHealth ? InOwner->HealthPotions : InOwner->ManaPotions;
		if (Count > 0 && Mode)
		{
			FTile Tile;
			Tile.Item = bHealth ? FName("HealthPotion") : FName("ManaPotion");
			Tile.Icon = bHealth ? Mode->HealthPotionIcon : Mode->ManaPotionIcon;
			Tile.Count = Count;
			Tile.Tip = Tr(bHealth ? TEXT("Doplní 40 % života\nKlikni nebo zmáčkni {0}: vypít") : TEXT("Doplní 40 % many\nKlikni nebo zmáčkni {0}: vypít"), { KeyBindings::GetName(bHealth ? EGameKey::HealthPotion : EGameKey::ManaPotion) });
			Tile.Click = [Weak, bHealth]()
			{
				if (Weak.IsValid())
				{
					bHealth ? Weak->UseHealthPotion() : Weak->UseManaPotion();
				}
			};
			Bag.Add(Tile);
		}
	}

	// veci na tele jsou rozlozene jako na postave
	const TSharedRef<SCanvas> Body = SNew(SCanvas);
	AddSlot(Body, FVector2D(0.25, 0.5), 3, Worn.Find(FName("Weapon")));
	AddSlot(Body, FVector2D(2.0, 0.0), 1, Worn.Find(FName("Helmet")));
	AddSlot(Body, FVector2D(2.0, 1.0), 2, Worn.Find(FName("Body")));
	AddSlot(Body, FVector2D(3.75, 1.0), 1, Worn.Find(FName("Shield")));
	AddSlot(Body, FVector2D(2.0, 3.0), 1, Worn.Find(FName("Boots")));

	const TSharedRef<SCanvas> Grid = SNew(SCanvas);
	const FTile* Taken[Rows][Columns] = {};
	bool bCovered[Rows][Columns] = {};
	for (const FTile& Tile : Bag)
	{
		Heights.Add(Tile.Item, Tile.Height);
	}
	Spots = Arrange(Heights, InOwner->BagSpots);
	for (const FTile& Tile : Bag)
	{
		if (const int32* Spot = Spots.Find(Tile.Item))
		{
			Taken[*Spot / Columns][*Spot % Columns] = &Tile;
			for (int32 Step = 0; Step < Tile.Height; ++Step)
			{
				bCovered[*Spot / Columns + Step][*Spot % Columns] = true;
			}
		}
	}
	InOwner->BagSpots.Append(Spots);
	for (int32 Row = 0; Row < Rows; ++Row)
	{
		for (int32 Column = 0; Column < Columns; ++Column)
		{
			if (Taken[Row][Column] || !bCovered[Row][Column])
			{
				AddSlot(Grid, FVector2D(Column, Row), Taken[Row][Column] ? Taken[Row][Column]->Height : 1, Taken[Row][Column]);
			}
		}
	}

	const ACombatCharacter* Character = InOwner->GetPawn<ACombatCharacter>();
	const UStatsComponent* Stats = Character ? Character->GetStats() : nullptr;
	const TSharedRef<SWidget> Inventory = MakeWindow(Tr(TEXT("Inventář")),
		SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[SAssignNew(BodyArea, SBox).WidthOverride(Cell * Columns).HeightOverride(Cell * 4)[Body]]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.0f, 6.0f, 0.0f, 8.0f)
		[
			Text(Stats ? Tr(TEXT("Útok {0}    Obrana {1}    Život {2}"), { FMath::RoundToInt(Stats->Attack + Character->GetWeapon().Damage), FString::Printf(TEXT("%.1f"), Stats->Defense), FMath::RoundToInt(Stats->MaxHP) }) : FString(), 11, Pale)
		]
		+ SVerticalBox::Slot().AutoHeight()[SAssignNew(GridArea, SBox).WidthOverride(Cell * Columns).HeightOverride(Cell * Rows)[Grid]]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 8.0f, 0.0f, 0.0f)
		[
			SNew(SBorder).BorderImage(FieldBrush()).HAlign(HAlign_Right).Padding(FMargin(12.0f, 6.0f))[Text(FString::Printf(TEXT("%d Yang"), InOwner->Yang), 13, Gold)]
		]);

	const TSharedRef<SHorizontalBox> Windows = SNew(SHorizontalBox);
	if (bSmith)
	{
		Windows->AddSlot().AutoWidth().VAlign(VAlign_Top).Padding(0.0f, 0.0f, 12.0f, 0.0f)[MakeSmith()];
	}
	Windows->AddSlot().AutoWidth()[Inventory];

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
			SNew(SBox).HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(FMargin(0.0f, 0.0f, 30.0f, 70.0f))[Windows]
		]
	];
}

TSharedRef<SWidget> SInventoryPanel::MakeSmith()
{
	const TWeakObjectPtr<ACombatPlayerController> Weak = Owner;
	const FName Item = Owner->GetSmithItem();
	const TSharedRef<SVerticalBox> List = SNew(SVerticalBox);

	auto Line = [&List](const FString& String, int32 Size, const FLinearColor& Color)
	{
		List->AddSlot().AutoHeight().Padding(0.0f, 3.0f)[Text(String, Size, Color, Size > 12 ? TEXT("Bold") : TEXT("Regular"))];
	};

	if (Item.IsNone())
	{
		Line(Tr(TEXT("Klikni v inventáři na věc,\nkterou chceš vylepšit.")), 12, Pale);
	}
	else if (Owner->GetUpgrade(Item) >= ACombatPlayerController::MaxUpgrade)
	{
		Line(Owner->GetItemName(Item), 14, Gold);
		Line(Tr(TEXT("Lepší už být nemůže.")), 12, Pale);
	}
	else
	{
		const int32 Price = Owner->GetUpgradePrice(Item);
		const bool bEnough = Owner->Yang >= Price;
		Line(Owner->GetItemName(Item), 14, Gold);
		Line(Tr(TEXT("Vylepšení na +{0}: o desetinu silnější"), { Owner->GetUpgrade(Item) + 1 }), 12, Pale);
		Line(Tr(TEXT("Šance na úspěch: {0} %"), { FMath::RoundToInt(Owner->GetUpgradeChance(Item) * 100.0f) }), 12, Pale);
		Line(Tr(TEXT("Cena: {0} Yang"), { Price }), 12, bEnough ? Pale : FLinearColor(1.0f, 0.3f, 0.2f));
		Line(Tr(TEXT("Když se to nepovede, věc o stupeň klesne.")), 10, FLinearColor(0.6f, 0.55f, 0.48f));

		const TSharedRef<SButton> Button = SNew(SButton).ButtonStyle(ChosenStyle()).IsFocusable(false).IsEnabled(bEnough).HAlign(HAlign_Center).ContentPadding(FMargin(0.0f, 10.0f))
			.OnClicked_Lambda([Weak, Item]()
			{
				if (Weak.IsValid())
				{
					Weak->UpgradeItem(Item);
				}
				return FReply::Handled();
			})
			[
				Text(Tr(TEXT("Vylepšit")), 14, FLinearColor::White)
			];
		List->AddSlot().AutoHeight().Padding(0.0f, 8.0f)[Button];
		Tiles.Add(FName("Upgrade"), Button);
	}

	auto Action = [this, &List, Weak, Item](const FString& Label, FName Name, bool bEnabled, void (ACombatPlayerController::*Use)(FName))
	{
		const TSharedRef<SButton> Button = SNew(SButton).ButtonStyle(ButtonStyle()).IsFocusable(false).IsEnabled(bEnabled).HAlign(HAlign_Center).ContentPadding(FMargin(0.0f, 9.0f))
			.OnClicked_Lambda([Weak, Item, Use]()
			{
				if (Weak.IsValid())
				{
					(Weak.Get()->*Use)(Item);
				}
				return FReply::Handled();
			})
			[
				Text(Label, 12, FLinearColor::White)
			];
		List->AddSlot().AutoHeight().Padding(0.0f, 3.0f)[Button];
		Tiles.Add(Name, Button);
	};
	if (const FBonusList* Bonuses = Owner->GetBonuses(Item))
	{
		for (const FItemBonus& Bonus : Bonuses->List)
		{
			Line(Bonus.Describe(), 11, FBonusList::GetColor(1));
		}
		const int32 Price = Owner->GetRerollPrice(Item);
		Action(Tr(TEXT("Přehodit bonusy za {0} Yang"), { Price }), FName("Reroll"), Owner->Yang >= Price, &ACombatPlayerController::RerollBonuses);
	}
	if (!Item.IsNone() && Item != Owner->GetEquippedWeapon() && !Owner->IsWorn(Item))
	{
		Action(Tr(TEXT("Prodat za {0} Yang"), { Owner->GetSellPrice(Item) }), FName("Sell"), true, &ACombatPlayerController::SellItem);
	}

	Line(Tr(TEXT("Lektvary")), 13, Gold);
	const ACombatGameMode* Mode = Owner->GetWorld()->GetAuthGameMode<ACombatGameMode>();
	const TSharedRef<SCanvas> Shelf = SNew(SCanvas);
	for (const bool bHealth : { true, false })
	{
		FTile Tile;
		Tile.Item = bHealth ? FName("BuyHealth") : FName("BuyMana");
		Tile.Icon = Mode ? (bHealth ? Mode->HealthPotionIcon : Mode->ManaPotionIcon) : nullptr;
		Tile.Tip = Tr(TEXT("Klikni: koupit za {0} Yang"), { ACombatPlayerController::PotionPrice });
		Tile.Click = [Weak, bHealth]()
		{
			if (Weak.IsValid())
			{
				Weak->BuyPotion(bHealth);
			}
		};
		AddSlot(Shelf, FVector2D(bHealth ? 0.0 : 1.1, 0.0), 1, &Tile);
	}
	List->AddSlot().AutoHeight()[SNew(SBox).HeightOverride(Cell)[Shelf]];
	Line(Tr(TEXT("jeden za {0} Yang"), { ACombatPlayerController::PotionPrice }), 11, Pale);

	return MakeWindow(Tr(TEXT("Kovář")), SNew(SBox).WidthOverride(300.0f)[List]);
}

FVector2D SInventoryPanel::GetTileCenter(FName Name) const
{
	const TWeakPtr<SWidget>* Found = Tiles.Find(Name);
	const TSharedPtr<SWidget> Tile = Found ? Found->Pin() : nullptr;
	return Tile ? FVector2D(Tile->GetTickSpaceGeometry().GetAbsolutePositionAtCoordinates(FVector2f(0.5f, 0.5f))) : FVector2D::ZeroVector;
}

FVector2D SInventoryPanel::GetCellCenter(int32 Column, int32 Row) const
{
	return FVector2D(GridArea->GetTickSpaceGeometry().LocalToAbsolute(FVector2f((Column + 0.5f) * Cell, (Row + 0.5f) * Cell)));
}

FReply SInventoryPanel::OnDragOver(const FGeometry& MyGeometry, const FDragDropEvent& Event)
{
	return Event.GetOperationAs<FItemDrag>() ? FReply::Handled() : FReply::Unhandled();
}

FReply SInventoryPanel::OnDrop(const FGeometry& MyGeometry, const FDragDropEvent& Event)
{
	const TSharedPtr<FItemDrag> Drag = Event.GetOperationAs<FItemDrag>();
	ACombatPlayerController* PC = Owner.Get();

	if (!Drag || !PC)
	{
		return FReply::Unhandled();
	}

	const bool bWeapon = PC->GetOwnedWeapons().Contains(Drag->Item);
	const bool bArmor = PC->GetOwnedArmor().Contains(Drag->Item);
	const bool bWorn = PC->GetEquippedWeapon() == Drag->Item || PC->IsWorn(Drag->Item);

	// zbozi z police u kovare se kupuje klikem, pretahnout nejde
	if (Spots.Contains(Drag->Item) || bWorn)
	{
		if (BodyArea->GetTickSpaceGeometry().IsUnderLocation(Event.GetScreenSpacePosition()))
		{
			if (!bWorn && bWeapon)
			{
				PC->EquipWeapon(Drag->Item);
			}
			else if (!bWorn && bArmor)
			{
				PC->WearArmor(Drag->Item);
			}
		}
		else if (GridArea->GetTickSpaceGeometry().IsUnderLocation(Event.GetScreenSpacePosition()))
		{
			const FVector2D At = GridArea->GetTickSpaceGeometry().AbsoluteToLocal(Event.GetScreenSpacePosition()) / Cell;
			const int32 Column = FMath::Clamp(FMath::FloorToInt(At.X), 0, Columns - 1);
			const int32 Row = FMath::FloorToInt(At.Y) - Drag->GrabbedRow;

			if (bWorn && bArmor)
			{
				// bez mece ani zbroje hrdina nechodi, ostatni kousky sundat jdou
				PC->BagSpots.Add(Drag->Item, FMath::Max(Row, 0) * Columns + Column);
				PC->WearArmor(Drag->Item);
			}
			else if (!bWorn)
			{
				MoveInBag(Drag->Item, FMath::Clamp(Row, 0, Rows - Heights[Drag->Item]) * Columns + Column);
				PC->RefreshPanel();
			}
		}
	}
	// okno se mohlo prave postavit znovu, dal uz na nej nesahat
	return FReply::Handled();
}

void SInventoryPanel::MoveInBag(FName Item, int32 Spot)
{
	TMap<FName, int32>& Saved = Owner->BagSpots;
	const int32 Old = Spots[Item];
	const int32 Height = Heights[Item];
	Saved.Add(Item, Spot);

	auto Touches = [](int32 A, int32 HeightA, int32 B, int32 HeightB)
	{
		return A % Columns == B % Columns && A / Columns < B / Columns + HeightB && B / Columns < A / Columns + HeightA;
	};

	for (const TPair<FName, int32>& Other : Spots)
	{
		if (Other.Key != Item && Touches(Spot, Height, Other.Value, Heights[Other.Key]))
		{
			// kdyz se stare misto nehodi, najde si nove pri kresleni
			Saved.Remove(Other.Key);
			if (Old / Columns + Heights[Other.Key] <= Rows && !Touches(Spot, Height, Old, Heights[Other.Key]))
			{
				Saved.Add(Other.Key, Old);
			}
		}
	}
}
