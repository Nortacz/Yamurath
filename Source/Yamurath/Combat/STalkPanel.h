#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class ACombatPlayerController;
class ASmith;
class SBox;
class SVerticalBox;

/** Rozhovor s postavou o ukolech. Bez postavy je to denik ukolu na klavese J. */
class STalkPanel : public SCompoundWidget
{
public:

	SLATE_BEGIN_ARGS(STalkPanel) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, ACombatPlayerController* InOwner, ASmith* InPerson);
	virtual ~STalkPanel() override;

	/** Znovu ukaze, co postava prave nabizi */
	void Refresh();

	/** Zmackne prvni tlacitko, totez co klavesa E */
	void Confirm();

	ASmith* GetPerson() const { return Person.Get(); }

	/** Stred prvniho tlacitka na obrazovce, pro testy, ktere klikaji mysi */
	FVector2D GetButtonCenter() const;

private:

	void AddLine(const FString& String, int32 Size, const FLinearColor& Color, float Gap = 4.0f, const TCHAR* Style = TEXT("Regular"));
	void ShowTalk();
	void ShowJournal();

	TWeakObjectPtr<ACombatPlayerController> Owner;
	TWeakObjectPtr<ASmith> Person;

	/** Co postava prave rika nahlas, prekresleni okna ji neprerusi */
	FName Spoken;
	TSharedPtr<SBox> Frame;
	TSharedPtr<SVerticalBox> List;
	TSharedPtr<SWidget> FirstButton;
	TFunction<void()> FirstAction;
};
