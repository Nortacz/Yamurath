#pragma once

#include "CoreMinimal.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Framework/Application/SlateApplication.h"
#include "Slate/SGameLayerManager.h"
#include "Widgets/SViewport.h"

/** Skutecna mys pro testy: jde pres okno jako od hrace. Klavesa poslana rovnou hre neodhali, ze ji okno zahodi. */
namespace TestMouse
{
	inline FVector2D ScreenCenter()
	{
		return FVector2D(GEngine->GameViewport->GetGameViewportWidget()->GetTickSpaceGeometry().GetAbsolutePositionAtCoordinates(FVector2f(0.5f, 0.5f)));
	}

	inline FPointerEvent Event(const FVector2D& At, const FVector2D& From, bool bLeft, const FKey& Button)
	{
		return FPointerEvent(0, At, From, bLeft ? TSet<FKey>{ EKeys::LeftMouseButton } : TSet<FKey>(), Button, 0.0f, FModifierKeysState());
	}

	inline void Move(const FVector2D& At, const FVector2D& From, bool bLeft)
	{
		FSlateApplication::Get().ProcessMouseMoveEvent(Event(At, From, bLeft, EKeys::Invalid), !bLeft);
	}

	inline void Left(const FVector2D& At, bool bDown)
	{
		FSlateApplication& Slate = FSlateApplication::Get();
		// skutecny klik okno hry nejdriv aktivuje; bez toho by se v okne na pozadi nedokoncil
		Slate.ProcessApplicationActivationEvent(true);
		if (bDown)
		{
			Move(At, At, false);
			Slate.ProcessMouseButtonDownEvent(nullptr, Event(At, At, true, EKeys::LeftMouseButton));
		}
		else
		{
			Slate.ProcessMouseButtonUpEvent(Event(At, At, false, EKeys::LeftMouseButton));
		}
	}

	inline void Drag(const FVector2D& From, const FVector2D& To)
	{
		Left(From, true);
		FVector2D Last = From;
		for (int32 Step = 1; Step <= 8; ++Step)
		{
			const FVector2D At = FMath::Lerp(From, To, Step / 8.0);
			Move(At, Last, true);
			Last = At;
		}
		Left(To, false);
	}
}
