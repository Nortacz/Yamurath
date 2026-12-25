#pragma once

#include "CoreMinimal.h"
#include "Combat/KeyBindings.h"
#include "Widgets/SCompoundWidget.h"

class ACombatPlayerController;
class SBox;
class SVerticalBox;

/** Jmeno ma predponu schvalne: SMenuPanel uz je uvnitr Slate a hotova hra (jeden program) na te shode padala.
 * Nastaveni se ctyrmi castmi: zvuk, grafika, ovladani a jazyk; ve hre k tomu zmena postavy a ukonceni */
class SMetinMenu : public SCompoundWidget
{
public:

	SLATE_BEGIN_ARGS(SMetinMenu) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, ACombatPlayerController* InOwner);

	/** Postavi znovu, co je prave videt */
	void Refresh();

	/** 0 nizka, 1 stredni, 2 vysoka, 3 Ultra, 4 Extrem. Ulozi se pro pristi spusteni. */
	static void ApplyQuality(int32 Quality);

	/** Extrem, stupen nad Ultra: je zvoleny? a jeho hodnoty, po spusteni hry se musi nastavit znovu */
	static bool IsExtreme();
	static void ApplyExtreme(bool bExtreme);

	/** 0 blizky, 1 stredni, 2 daleky. Jak daleko se kresli stromy, trava, kameny a domy. */
	static void ApplyViewDistance(int32 Distance);

	/** 0 vypnute, 1 jednoduche, 2 plne */
	static void ApplyShadows(int32 Shadows);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override;
	virtual FReply OnPreviewMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply OnMouseWheel(const FGeometry& Geometry, const FPointerEvent& Event) override;

	/** Stred tlacitka na obrazovce, pro zkousku skutecnym klikem. Nula, kdyz tam tlacitko neni */
	FVector2D GetCenter(FName Spot) const;

private:

	enum class EPage { Main, Sound, Graphics, Controls, Language };

	void Open(EPage NewPage);
	void ShowMain();
	void ShowSound();
	void ShowGraphics();
	void ShowControls();
	void ShowLanguage();

	void AddTitle(const FString& Text, int32 Size);
	void AddButton(FName Spot, const FString& Text, TFunction<void()> Action);

	/** Volby vedle sebe */
	void AddChoice(FName Spot, std::initializer_list<const TCHAR*> Names, int32 Current, TFunction<void(int32)> Apply);

	/** Nova klavesa pro radek, ktery na ni ceka; Esc nemeni nic */
	void TakeKey(const FKey& Key);

	TWeakObjectPtr<ACombatPlayerController> Owner;
	TSharedPtr<SBox> Frame;
	TSharedPtr<SVerticalBox> List;
	TMap<FName, TSharedPtr<SWidget>> Spots;
	EPage Page = EPage::Main;

	/** Radek, ktery ceka na klavesu, Count = zadny */
	EGameKey Waiting = EGameKey::Count;
};
