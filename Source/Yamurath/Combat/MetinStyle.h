#pragma once

#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Styling/CoreStyle.h"
#include "Styling/SlateTypes.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

/** Spolecny vzhled oken ve hre */
namespace MetinStyle
{
	inline const FLinearColor Gold(1.0f, 0.72f, 0.25f);
	inline const FLinearColor Pale(0.85f, 0.8f, 0.7f);

	/** Obrazek z Tools/make_windows.py. S okraji (v bodech obrazku) se roztahne bez pokrivenych rohu */
	inline FSlateBrush Skin(const TCHAR* Name, float SideX = 0.0f, float SideY = 0.0f)
	{
		FSlateBrush Brush;
		if (UTexture2D* Texture = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Metin/Icons/T_%s.T_%s"), Name, Name)))
		{
			// stetce jsou staticke, pred uklizecem pameti by obrazek neochranily
			Texture->AddToRoot();
			Brush.SetResourceObject(Texture);
			Brush.ImageSize = FVector2f(Texture->GetSizeX(), Texture->GetSizeY());
			Brush.DrawAs = SideX > 0.0f ? ESlateBrushDrawType::Box : ESlateBrushDrawType::Image;
			Brush.Margin = FMargin(SideX / Texture->GetSizeX(), SideY / Texture->GetSizeY());
		}
		return Brush;
	}

	inline const FSlateBrush* WindowBrush()
	{
		static const FSlateBrush Brush = Skin(TEXT("Okno"), 44.0f, 44.0f);
		return &Brush;
	}

	/** Cervena lista s nazvem okna, vysoka 40 */
	inline const FSlateBrush* TitleBrush()
	{
		static const FSlateBrush Brush = Skin(TEXT("OknoLista"), 60.0f, 19.0f);
		return &Brush;
	}

	inline const FSlateBrush* RuleBrush()
	{
		static const FSlateBrush Brush = Skin(TEXT("OknoCara"), 80.0f, 5.0f);
		return &Brush;
	}

	/** Prohloubene pole s hodnotou */
	inline const FSlateBrush* FieldBrush()
	{
		static const FSlateBrush Brush = Skin(TEXT("Udaj"), 10.0f, 10.0f);
		return &Brush;
	}

	/** Bublina s popisem veci, na kovane rohy je mala */
	inline const FSlateBrush* TipBrush()
	{
		static const FSlateRoundedBoxBrush Brush(FLinearColor(0.012f, 0.009f, 0.007f, 0.96f), 3.0f, FLinearColor(0.42f, 0.27f, 0.09f), 1.5f);
		return &Brush;
	}

	inline FButtonStyle MakeButtonStyle(const TCHAR* Normal, const TCHAR* Hovered, const TCHAR* Pressed, float Side)
	{
		return FButtonStyle()
			.SetNormal(Skin(Normal, Side, Side))
			.SetHovered(Skin(Hovered, Side, Side))
			.SetPressed(Skin(Pressed, Side, Side))
			.SetDisabled(Skin(Normal, Side, Side))
			.SetNormalPadding(FMargin(0.0f))
			.SetPressedPadding(FMargin(0.0f, 2.0f, 0.0f, 0.0f));
	}

	inline const FButtonStyle* ButtonStyle()
	{
		static const FButtonStyle Style = MakeButtonStyle(TEXT("Tlacitko"), TEXT("TlacitkoMys"), TEXT("TlacitkoStisk"), 18.0f);
		return &Style;
	}

	/** Cervene: hlavni tlacitko okna nebo volba, ktera prave plati */
	inline const FButtonStyle* ChosenStyle()
	{
		static const FButtonStyle Style = MakeButtonStyle(TEXT("TlacitkoCervene"), TEXT("TlacitkoCerveneMys"), TEXT("TlacitkoStisk"), 18.0f);
		return &Style;
	}

	inline const FButtonStyle* CloseStyle()
	{
		static const FButtonStyle Style = MakeButtonStyle(TEXT("Krizek"), TEXT("KrizekMys"), TEXT("KrizekMys"), 0.0f);
		return &Style;
	}

	inline TSharedRef<STextBlock> Text(const FString& String, int32 Size, const FLinearColor& Color, const TCHAR* Style = TEXT("Bold"))
	{
		return SNew(STextBlock).Text(FText::FromString(String)).Font(FCoreStyle::GetDefaultFontStyle(Style, Size)).ColorAndOpacity(Color).ShadowOffset(FVector2D(1.0, 1.0)).ShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.9f));
	}

	/** Okna jsou kreslena pro Full HD, na jinem rozliseni zaberou stejnou cast obrazovky */
	inline float GetScale(const UWorld* World)
	{
		FVector2D Size(1920.0, 1080.0);
		if (World && World->GetGameViewport())
		{
			World->GetGameViewport()->GetViewportSize(Size);
		}
		return FMath::Max(0.4f, static_cast<float>(Size.Y) / 1080.0f);
	}

	/** Zlate tlacitko, text je uz prelozeny */
	inline TSharedRef<SWidget> Button(const FString& String, TFunction<void()> Action, bool bChosen = false, int32 Size = 15)
	{
		return SNew(SButton)
			.IsFocusable(false)
			.ButtonStyle(bChosen ? ChosenStyle() : ButtonStyle())
			.HAlign(HAlign_Center).VAlign(VAlign_Center)
			.OnClicked_Lambda([Action]() { Action(); return FReply::Handled(); })
			[
				Text(String, Size, FLinearColor(1.0f, 0.86f, 0.55f))
			];
	}

	/** Okno jako v Metinu: ramecek, cervena lista s nazvem a krizek, kdyz je cim zavrit */
	inline TSharedRef<SWidget> Window(const FString& Title, const TSharedRef<SWidget>& Content, TFunction<void()> Close = nullptr, const FMargin& Padding = FMargin(20.0f, 14.0f, 20.0f, 18.0f))
	{
		const TSharedRef<SOverlay> Bar = SNew(SOverlay)
			+ SOverlay::Slot()[ SNew(SImage).Image(TitleBrush()) ]
			+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(44.0f, 0.0f)[ Text(Title, 14, FLinearColor(1.0f, 0.86f, 0.55f)) ];
		if (Close)
		{
			Bar->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(0.0f, 0.0f, 4.0f, 0.0f)
			[
				SNew(SBox).WidthOverride(30.0f).HeightOverride(30.0f)
				[
					SNew(SButton).IsFocusable(false).ButtonStyle(CloseStyle()).OnClicked_Lambda([Close]() { Close(); return FReply::Handled(); })
				]
			];
		}
		return SNew(SBorder).BorderImage(WindowBrush()).Padding(FMargin(12.0f))
			// klik vedle tlacitka nesmi projit do hry a spustit utok
			.OnMouseButtonDown_Lambda([](const FGeometry&, const FPointerEvent&) { return FReply::Handled(); })
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[ SNew(SBox).HeightOverride(40.0f)[ Bar ] ]
				+ SVerticalBox::Slot().AutoHeight().Padding(Padding)[ Content ]
			];
	}

	/** Stred policka na obrazovce, pro zkousky skutecnym klikem */
	inline FVector2D GetCenter(const TSharedPtr<SWidget>& Widget)
	{
		return Widget ? FVector2D(Widget->GetTickSpaceGeometry().GetAbsolutePositionAtCoordinates(FVector2f(0.5f, 0.5f))) : FVector2D::ZeroVector;
	}
}
