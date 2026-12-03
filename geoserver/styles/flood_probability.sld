<?xml version="1.0" encoding="UTF-8"?>
<StyledLayerDescriptor version="1.0.0" xmlns="http://www.opengis.net/sld" xmlns:ogc="http://www.opengis.net/ogc" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.opengis.net/sld http://schemas.opengis.net/sld/1.0.0/StyledLayerDescriptor.xsd">
  <NamedLayer>
    <Name>flood_probability</Name>
    <UserStyle>
      <Title>ML flood probability (0-1)</Title>
      <FeatureTypeStyle>
        <Rule>
          <RasterSymbolizer>
            <Opacity>0.8</Opacity>
            <ColorMap type="ramp">
              <ColorMapEntry color="#000000" quantity="-1" opacity="0" label="No data"/>
              <ColorMapEntry color="#ffffff" quantity="0.05" opacity="0" label="&lt; 5%"/>
              <ColorMapEntry color="#c6dbef" quantity="0.2" label="20%"/>
              <ColorMapEntry color="#6baed6" quantity="0.4" label="40%"/>
              <ColorMapEntry color="#fd8d3c" quantity="0.6" label="60%"/>
              <ColorMapEntry color="#e31a1c" quantity="0.8" label="80%"/>
              <ColorMapEntry color="#67000d" quantity="1" label="100%"/>
            </ColorMap>
          </RasterSymbolizer>
        </Rule>
      </FeatureTypeStyle>
    </UserStyle>
  </NamedLayer>
</StyledLayerDescriptor>
