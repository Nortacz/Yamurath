#pragma once

#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
#include "UObject/StrongObjectPtr.h"
#include "Widgets/SLeafWidget.h"

class ACombatPlayerController;
class UMaterialInstanceDynamic;

/** Mapa sveta: kulaty vyrez kolem hrace, nebo cely papir s kameny Yamur. Papir kresli Tools/make_map.py, znacky tady. */
class SMetinMap : public SLeafWidget
{
public:

	SLATE_BEGIN_ARGS(SMetinMap) : _Big(false) {}
		SLATE_ARGUMENT(bool, Big)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, ACombatPlayerController* InOwner);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& CullingRect, FSlateWindowElementList& Elements, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(236.0, 250.0); }

private:

	TWeakObjectPtr<ACombatPlayerController> Owner;
	/** Pro kazdy jazyk jeden papir */
	TStrongObjectPtr<UMaterialInstanceDynamic> Rounds[2];
	FSlateBrush Papers[2];
	FSlateBrush Frame;
	FSlateBrush Arrow;
	FSlateBrush Dot;
	bool bBig = false;
};
