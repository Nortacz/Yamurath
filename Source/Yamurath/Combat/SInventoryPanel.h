#pragma once

#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
#include "Widgets/SCompoundWidget.h"

class ACombatPlayerController;
class SCanvas;
class UTexture2D;

/**
 * Inventar jako v Metinu: nahore veci na tele, pod nimi mrizka policek s obrazky.
 * Klik vec nasadi, sunda nebo vypije, tazenim mysi se vec presune jinam nebo na telo. U kovare klik vec vybere a vedle je okno s vylepsenim a lektvary.
 */
class SInventoryPanel : public SCompoundWidget
{
public:

	SLATE_BEGIN_ARGS(SInventoryPanel) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, ACombatPlayerController* InOwner, bool bInSmith);

	/** Stred policka s veci na obrazovce, nula kdyz tam neni. Pro testy, ktere klikaji mysi */
	FVector2D GetTileCenter(FName Name) const;

	/** Stred policka v mrizce na obrazovce */
	FVector2D GetCellCenter(int32 Column, int32 Row) const;

	/** Vejde se do mrizky jeste jeden kus tehle veci? */
	static bool HasRoomFor(const ACombatPlayerController* PC, FName Item);

	virtual FReply OnDragOver(const FGeometry& MyGeometry, const FDragDropEvent& Event) override;
	virtual FReply OnDrop(const FGeometry& MyGeometry, const FDragDropEvent& Event) override;

private:

	/** Jedna vec v okne; Height je v polickach */
	struct FTile
	{
		FName Item;
		UTexture2D* Icon = nullptr;
		int32 Height = 1;
		int32 Count = 0;
		FString Tip;
		bool bAllowed = true;
		TFunction<void()> Click;
	};

	/** Policko velke Width x Height na miste At, volitelne s veci uvnitr */
	void AddSlot(const TSharedRef<SCanvas>& Canvas, const FVector2D& At, int32 Height, const FTile* Tile);

	TSharedRef<SWidget> MakeWindow(const FString& Title, const TSharedRef<SWidget>& Content) const;
	TSharedRef<SWidget> MakeSmith();

	TWeakObjectPtr<ACombatPlayerController> Owner;
	bool bSmith = false;

	/** Najde misto kazde veci (jmeno a vyska v polickach). Drzi se ulozenych mist, a kdyz by se pak neco neveslo, srovna mrizku znovu */
	static TMap<FName, int32> Arrange(const TMap<FName, int32>& Items, const TMap<FName, int32>& Saved);

	/** Polozi vec do mrizky; co lezelo pod ni, jde na jeji stare misto, kdyz se tam vejde */
	void MoveInBag(FName Item, int32 Spot);

	/** Vysky veci v mrizce a kam se ktera vesla */
	TMap<FName, int32> Heights;
	TMap<FName, int32> Spots;

	/** Veci na tele, ktere jdou sundat nebo vymenit */
	TSharedPtr<SWidget> BodyArea;
	TSharedPtr<SWidget> GridArea;

	/** Obrazky musi zit stejne dlouho jako okno */
	TArray<TSharedPtr<FSlateBrush>> Brushes;
	TMap<FName, TWeakPtr<SWidget>> Tiles;
};
