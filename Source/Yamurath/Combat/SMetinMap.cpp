#include "Combat/SMetinMap.h"
#include "Combat/Language.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Combat/StatsComponent.h"
#include "CombatGameMode.h"
#include "CombatPlayerController.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "World/MetinStone.h"
#include "World/Monster.h"
#include "World/Smith.h"

/** Svet meri 768 x 768 m, osa Y miri na mape nahoru a X doleva, stejne jako v Tools/make_map.py */
static constexpr double WorldSize = 76800.0;

/** Kolik sveta ukaze kulata mapa */
static constexpr double RoundView = 13000.0;
static const FVector2D RoundCenter(118.0, 118.0);
static constexpr double RoundRadius = 100.0;

static FVector2D ToMap(const FVector& Location)
{
	return FVector2D(0.5 - Location.X / WorldSize, 0.5 - Location.Y / WorldSize);
}

void SMetinMap::Construct(const FArguments& InArgs, ACombatPlayerController* InOwner)
{
	Owner = InOwner;
	bBig = InArgs._Big;
	Dot = FSlateRoundedBoxBrush(FLinearColor::White, 32.0f, FLinearColor(0.0f, 0.0f, 0.0f, 0.8f), 1.5f);
	// pevny polomer vetsi nez tecka by ji celou smazal
	Dot.OutlineSettings.RoundingType = ESlateBrushRoundingType::HalfHeightRadius;
	Arrow.SetResourceObject(ACombatGameMode::FindArt(InOwner, "Sipka"));

	// nazvy mist jsou na papire nakreslene, kazdy jazyk ma svuj obrazek
	UTexture2D* Pictures[] = { ACombatGameMode::FindArt(InOwner, "Mapa"), ACombatGameMode::FindArt(InOwner, "MapaEn") };
	if (bBig)
	{
		Papers[0].SetResourceObject(Pictures[0]);
		Papers[1].SetResourceObject(Pictures[1]);
	}
	else
	{
		Frame.SetResourceObject(ACombatGameMode::FindArt(InOwner, "MapaRam"));
		for (int32 Index = 0; Index < 2; ++Index)
		{
			Rounds[Index] = TStrongObjectPtr<UMaterialInstanceDynamic>(UMaterialInstanceDynamic::Create(ACombatGameMode::FindUIMaterial(InOwner, "Mapa"), nullptr));
			Rounds[Index]->SetScalarParameterValue(FName("Zoom"), static_cast<float>(RoundView / WorldSize));
			Rounds[Index]->SetTextureParameterValue(FName("PaperTex"), Pictures[Index]);
			Papers[Index].SetResourceObject(Rounds[Index].Get());
		}
	}

	// znacky se hybou kazdy snimek
	ForceVolatile(true);
}

int32 SMetinMap::OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& CullingRect, FSlateWindowElementList& Elements, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	const APawn* Player = Owner.IsValid() ? Owner->GetPawn() : nullptr;
	if (!Player)
	{
		return Layer;
	}

	const FVector2D Here = ToMap(Player->GetActorLocation());
	const FVector2D Size = bBig ? FVector2D(Geometry.GetLocalSize()) : FVector2D(RoundRadius * 2.0);
	const FVector2D Corner = bBig ? FVector2D::ZeroVector : RoundCenter - FVector2D(RoundRadius);

	auto Box = [&](const FSlateBrush& Brush, const FVector2D& Center, const FVector2D& BoxSize, const FLinearColor& Color, double Turn = 0.0)
	{
		// kulate tecky otocene kresleni neumi
		if (&Brush == &Dot)
		{
			FSlateDrawElement::MakeBox(Elements, Layer, Geometry.ToPaintGeometry(BoxSize, FSlateLayoutTransform(Center - BoxSize * 0.5)), &Brush, ESlateDrawEffect::None, Color);
			return;
		}
		FSlateDrawElement::MakeRotatedBox(Elements, Layer, Geometry.ToPaintGeometry(BoxSize, FSlateLayoutTransform(Center - BoxSize * 0.5)), &Brush, ESlateDrawEffect::None,
			static_cast<float>(FMath::DegreesToRadians(Turn)), TOptional<FVector2D>(), FSlateDrawElement::RelativeToElement, Color);
	};

	// vrati false, kdyz bod lezi mimo kulaty vyrez
	auto Find = [&](const FVector& Location, FVector2D& Out)
	{
		const FVector2D Place = ToMap(Location);
		const FVector2D Offset = bBig ? Place - FVector2D(0.5) : (Place - Here) * (WorldSize / RoundView);
		Out = Corner + Size * 0.5 + Offset * Size;
		return bBig || Offset.Size() < 0.47;
	};

	const int32 Shown = Language::Get();
	if (Rounds[Shown])
	{
		Rounds[Shown]->SetVectorParameterValue(FName("Center"), FLinearColor(Here.X, Here.Y, 0.0f));
	}
	Box(Papers[Shown], Corner + Size * 0.5, Size, FLinearColor::White);
	++Layer;

	const FSlateFontInfo Font = FCoreStyle::GetDefaultFontStyle("Bold", 11, FFontOutlineSettings(2, FLinearColor(0.95f, 0.85f, 0.62f, 0.9f)));
	auto Write = [&](const FString& Text, const FVector2D& Position, const FLinearColor& Color)
	{
		// 6.4 px na znak staci na vystredeni popisku; nad teckou se neplete s nazvy mist na pergamenu
		const FVector2D At(Position.X - Text.Len() * 3.2, Position.Y - 29.0);
		FSlateDrawElement::MakeText(Elements, Layer + 1, Geometry.ToPaintGeometry(FVector2D(260.0, 18.0), FSlateLayoutTransform(At)), Text, Font, ESlateDrawEffect::None, Color);
	};

	UWorld* World = Owner->GetWorld();
	FVector2D At;
	for (TActorIterator<AMetinStone> It(World); It; ++It)
	{
		if (Find(It->GetActorLocation(), At))
		{
			const UStatsComponent* Stats = It->GetStats();
			const FLinearColor Color = Stats->IsDead() ? FLinearColor(0.25f, 0.2f, 0.2f) : FLinearColor(0.55f, 0.02f, 0.35f);
			Box(Dot, At, FVector2D(bBig ? 17.0 : 13.0), Color);
			if (bBig)
			{
				Write(FString::Printf(TEXT("Lv %d  %s"), Stats->Level, *Tr(Stats->DisplayName)), At, FLinearColor(0.12f, 0.02f, 0.01f));
			}
		}
	}
	for (TActorIterator<ASmith> It(World); It; ++It)
	{
		if (Find(It->GetActorLocation(), At))
		{
			const EQuestState State = Owner->GetQuestState(Owner->GetQuestOf(*It));
			const bool bNews = State == EQuestState::Offered || State == EQuestState::Ready;
			Box(Dot, At, FVector2D(bBig ? 13.0 : 11.0) * (bNews ? 1.3 : 1.0), bNews ? FLinearColor(1.0f, 0.62f, 0.02f) : FLinearColor(0.1f, 0.55f, 0.9f));
			// lide ve vesnici stoji blizko sebe, jmena by se prekryvala
			if (bBig && bNews)
			{
				Write(Tr(It->Title), At, FLinearColor(0.45f, 0.16f, 0.0f));
			}
		}
	}
	for (const TPair<FName, int32>& Quest : Owner->GetActiveQuests())
	{
		const FQuestRow* Row = Owner->FindQuest(Quest.Key);
		if (Row && !Row->Place.IsZero() && Quest.Value < Row->Count && Find(FVector(Row->Place, 0.0), At))
		{
			Box(Dot, At, FVector2D(bBig ? 24.0 : 20.0), FLinearColor(1.0f, 0.62f, 0.02f, 0.55f));
			if (bBig)
			{
				Write(Tr(Row->Title), At, FLinearColor(0.45f, 0.16f, 0.0f));
			}
		}
	}
	if (!bBig)
	{
		for (TActorIterator<AMonster> It(World); It; ++It)
		{
			if (!It->GetStats()->IsDead() && Find(It->GetActorLocation(), At))
			{
				Box(Dot, At, FVector2D(It->IsAngry() ? 9.0 : 7.0), It->IsAngry() ? FLinearColor(1.0f, 0.02f, 0.0f) : FLinearColor(0.75f, 0.2f, 0.03f));
			}
		}
	}

	if (Find(Player->GetActorLocation(), At))
	{
		++Layer;
		Box(Arrow, At, FVector2D(bBig ? 30.0 : 24.0), FLinearColor::White, Player->GetActorRotation().Yaw - 90.0);
	}
	if (!bBig)
	{
		++Layer;
		Box(Frame, FVector2D(118.0, 125.0), FVector2D(236.0, 250.0), FLinearColor::White);
	}

	return Layer + 1;
}
