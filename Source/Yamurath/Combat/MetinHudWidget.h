#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "MetinHudWidget.generated.h"

class UCanvasPanel;
class UImage;
class UMaterialInstanceDynamic;
class UNativeWidgetHost;
class UProgressBar;
class UTextBlock;

/** Japonsky spodni panel: nadoby se zivotem a manou, kouzla s odpocitavanim, lektvary, zkusenosti. Nahore cil a mapa. Obrazky kresli Tools/make_ui.py, vzhled jde nahradit Blueprintem odvozenym z teto tridy. */
UCLASS()
class UMetinHudWidget : public UUserWidget
{
	GENERATED_BODY()

public:

	virtual bool Initialize() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

	/** Velka mapa pres obrazovku, klavesa M */
	void ToggleMap();
	bool IsMapOpen() const;

private:

	UImage* AddImage(UCanvasPanel* Root, FName Art, const FVector2D& Anchor, const FVector2D& Position, const FVector2D& Size);
	UMaterialInstanceDynamic* AddMaterial(UCanvasPanel* Root, FName Name, const FVector2D& Anchor, const FVector2D& Position, const FVector2D& Size);
	UProgressBar* AddBar(UCanvasPanel* Root, const FVector2D& Anchor, const FVector2D& Position, const FVector2D& Size, const FLinearColor& Color);
	UTextBlock* AddText(UCanvasPanel* Root, const FVector2D& Anchor, const FVector2D& Position, const FVector2D& Size, int32 FontSize);
	UNativeWidgetHost* AddMap(UCanvasPanel* Root, bool bBig, const FVector2D& Anchor, const FVector2D& Position, const FVector2D& Size);

	/** Hladina se dorovnava plynule a pri malem mnozstvi se zacne varit */
	void UpdateVessel(UMaterialInstanceDynamic* Material, float& Shown, float Real, float DeltaTime);
	void UpdateSlot(int32 Index, float Cooldown, float Left, bool bUsable, float DeltaTime);

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> HPVessel;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> MPVessel;

	UPROPERTY()
	TObjectPtr<UProgressBar> XPBar;

	/** Rozdelane ukoly pod kulatou mapou */
	UPROPERTY()
	TObjectPtr<UTextBlock> QuestText;

	/** Vydrz sprintu, je videt jen kdyz neni plna */
	UPROPERTY()
	TObjectPtr<UProgressBar> StaminaBar;

	UPROPERTY()
	TObjectPtr<UProgressBar> TargetBar;

	UPROPERTY()
	TObjectPtr<UImage> TargetFrame;

	UPROPERTY()
	TObjectPtr<UTextBlock> HPText;

	UPROPERTY()
	TObjectPtr<UTextBlock> MPText;

	UPROPERTY()
	TObjectPtr<UTextBlock> XPText;

	UPROPERTY()
	TObjectPtr<UTextBlock> LevelText;

	UPROPERTY()
	TObjectPtr<UTextBlock> TargetText;

	UPROPERTY()
	TObjectPtr<UNativeWidgetHost> BigMap;

	UPROPERTY()
	TObjectPtr<UNativeWidgetHost> RoundMap;

	/** Ctyri kouzla a dva lektvary */
	UPROPERTY()
	TArray<TObjectPtr<UMaterialInstanceDynamic>> SlotIcons;

	/** Klavesa v rohu policka */
	UPROPERTY()
	TArray<TObjectPtr<UTextBlock>> SlotKeys;

	/** Zbyvajici vteriny, u lektvaru pocet */
	UPROPERTY()
	TArray<TObjectPtr<UTextBlock>> SlotTexts;

	/** Zablesk policka, kdyz je kouzlo zase pripravene, 1 az 0 */
	TArray<float> SlotFlash;
	TArray<float> SlotLeft;

	float HPShown = 1.0f;
	float MPShown = 1.0f;
};
