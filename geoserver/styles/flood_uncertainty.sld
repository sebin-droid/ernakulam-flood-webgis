<?xml version="1.0" encoding="UTF-8"?>
<StyledLayerDescriptor version="1.0.0" xmlns="http://www.opengis.net/sld" xmlns:ogc="http://www.opengis.net/ogc" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.opengis.net/sld http://schemas.opengis.net/sld/1.0.0/StyledLayerDescriptor.xsd">
  <NamedLayer>
    <Name>flood_uncertainty</Name>
    <UserStyle>
      <Title>Model disagreement (std of probabilities)</Title>
      <FeatureTypeStyle>
        <Rule>
          <RasterSymbolizer>
            <Opacity>0.8</Opacity>
            <ColorMap type="ramp">
              <ColorMapEntry color="#000000" quantity="-1" opacity="0" label="No data"/>
              <ColorMapEntry color="#ffffff" quantity="0.05" opacity="0" label="Models agree"/>
              <ColorMapEntry color="#fcc5c0" quantity="0.1" label="0.1"/>
              <ColorMapEntry color="#c51b8a" quantity="0.25" label="0.25"/>
              <ColorMapEntry color="#49006a" quantity="0.4" label="Models disagree"/>
            </ColorMap>
          </RasterSymbolizer>
        </Rule>
      </FeatureTypeStyle>
    </UserStyle>
  </NamedLayer>
</StyledLayerDescriptor>
