#pragma once

#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
#include "Widgets/SCompoundWidget.h"

class ACombatPlayerController;
class SBox;
class SEditableTextBox;

/** Uvodni obrazovka: logo a tlacitka pres zivy zaber vesnice, za tlacitkem Hrat vyber ze ctyr postav */
class SMetinTitle : public SCompoundWidget
{
public:

	SLATE_BEGIN_ARGS(SMetinTitle) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, ACombatPlayerController* InOwner);

	/** Postavi znovu, co je prave videt, treba po zmene jazyka */
	void Refresh();

	/** Stred tlacitka na obrazovce, pro zkousku skutecnym klikem. Nula, kdyz tam tlacitko neni */
	FVector2D GetCenter(FName Spot) const;

private:

	void ShowMenu();
	void ShowCharacters();

	/** Zpatky na uvodni obrazovku */
	void LeaveCharacters();
	void Choose(int32 Slot);

	/** Udaje o vybrane postave; kdyz jeji soubor nejde precist, jen tlacitka */
	TSharedRef<SWidget> MakeCharacter(bool bReadable);
	TSharedRef<SWidget> MakeCreation(TSharedPtr<SEditableTextBox>& Field);

	/** Hlavni tlacitko je cervene, text je uz prelozeny */
	TSharedRef<SWidget> MakeButton(FName Spot, const FString& Text, TFunction<void()> Action, bool bMain = false, int32 Size = 14);

	TWeakObjectPtr<ACombatPlayerController> Owner;
	FSlateBrush Logo;
	TSharedPtr<SBox> Page;
	TMap<FName, TSharedPtr<SWidget>> Spots;
	FString NewName;
	bool bCharacters = false;

	/** Je videt okenko, ktere se pta, jestli postavu opravdu smazat */
	bool bDeleting = false;
};
